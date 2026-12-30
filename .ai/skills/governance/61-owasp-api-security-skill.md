# OWASP API Security Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Garantir que APIs REST, GraphQL e RPC sejam projetadas, implementadas e auditadas contra o **OWASP API Security Top 10 (2023)**, prevenindo falhas de autorização em nível de objeto (BOLA/IDOR), função (BFLA), propriedade (BOPLA / Mass Assignment), consumo irrestrito de recursos, SSRF e exposição indevida de inventário.

## Inputs
- Especificação OpenAPI / GraphQL Schema / contratos de endpoints
- Código-fonte de controllers, routers, serializers/DTOs e middlewares de autenticação/autorização
- Configuração de API Gateway, CORS, Rate Limiting e WAF

## Outputs
- Relatório de conformidade OWASP API Top 10 com severidade (Critical/High/Medium/Low)
- Matriz de autorização por endpoint (Subject × Action × Resource × Ownership)
- Plano de remediação com código seguro e testes de regressão de segurança

## Cobertura OWASP API Top 10 (2023)

| ID | Risco | Vetor Típico | Mitigação Obrigatória |
| :--- | :--- | :--- | :--- |
| **API1** | Broken Object Level Authorization (BOLA / IDOR) | Trocar `user_id` ou `order_id` na URL/body | Validar ownership/tenant em **toda** query de leitura/escrita; usar UUIDv4/ULID |
| **API2** | Broken Authentication | Tokens sem expiração, `alg: none`, brute force | JWT com `exp`/`iss`/`aud`, algoritmo fixo (`RS256`/`EdDSA`), MFA, lockout progressivo |
| **API3** | Broken Object Property Level Authorization (BOPLA) | Mass assignment (`is_admin=true`) ou vazamento de campos internos | DTOs explícitos de entrada e saída (allowlist); nunca fazer bind direto no ORM |
| **API4** | Unrestricted Resource Consumption | Paginação sem limite, uploads gigantes, GraphQL deep nesting | `limit <= 100`, timeouts estritos, quotas por tenant, depth/complexity limit |
| **API5** | Broken Function Level Authorization (BFLA) | Usuário comum chamando `/admin/*` ou `DELETE` | Deny-by-default; RBAC/ABAC centralizado em middleware/decorator |
| **API6** | Unrestricted Access to Sensitive Business Flows | Automação abusiva de checkout, cupons, criação de contas | Rate limit comportamental, idempotency keys, detecção de bots/anomalias |
| **API7** | Server Side Request Forgery (SSRF) | API busca URL fornecida pelo usuário (`webhook_url`, `avatar_url`) | Allowlist de domínios/esquemas (`https`), bloqueio de IPs privados/metadata (`169.254.169.254`) |
| **API8** | Security Misconfiguration | CORS `*` com credenciais, stack traces em produção, debug ativo | Headers de segurança, CORS explícito, erros padronizados (RFC 7807) sem stack trace |
| **API9** | Improper Inventory Management | Versões antigas (`/v1/`) esquecidas sem patches ou docs | Catálogo versionado de APIs, sunset headers, descomissionamento formal |
| **API10** | Unsafe Consumption of APIs | Confiar cegamente em respostas de APIs de terceiros | Validar schema/tipo de respostas externas, timeouts, circuit breaker e sanitização |

## Invariantes
- **Zero Trust em IDs:** Todo acesso a objeto DEVE verificar `resource.tenant_id == current_user.tenant_id` e permissão explícita.
- **Allowlist de Propriedades:** Nenhum payload JSON pode ser repassado diretamente para `Model(**payload)` ou `UPDATE` genérico.
- **Deny-by-Default:** Todo endpoint sem política explícita de autorização deve rejeitar requisições com `403 Forbidden`.
- **Paginação Limitada:** Toda listagem deve impor teto máximo de itens por página e timeout de consulta.
- **Erros Seguros:** Nunca expor stack traces, queries SQL, versões de bibliotecas ou caminhos internos em respostas HTTP.

## Interfaces
- `09-security-skill.md` — Política global de segurança
- `15-api-skill.md` — Design e contratos de API
- `30-rate-limiting-skill.md` — Proteção contra abuso e API4
- `50-authentication-skill.md` & `51-authorization-skill.md` — Identidade e controle de acesso
- `framework/engines/security.py` — `SecurityEngine` (detecção automatizada)

## Quando Usar
- Ao projetar ou revisar qualquer endpoint REST, GraphQL ou gRPC
- Antes de expor APIs públicas, B2B ou webhooks
- Durante auditorias de segurança e testes de penetração de API

## Quando NÃO Usar
- Para bibliotecas internas puramente locais sem superfície de rede (use `09-security-skill.md`)

## Anti-Patterns
- ❌ Confiar em IDs sequenciais (`1, 2, 3`) sem checagem de ownership
- ❌ Usar `request.json()` direto no construtor do modelo ORM (Mass Assignment)
- ❌ Retornar o objeto ORM inteiro na resposta (vazamento de `password_hash`, `internal_notes`, `reset_token`)
- ❌ Configurar `Access-Control-Allow-Origin: *` junto com `Access-Control-Allow-Credentials: true`
- ❌ Manter endpoints `/v1/` sem autenticação ou sem rate limit após lançar `/v2/`

## Exemplos

### Exemplo 1: Prevenção de BOLA (API1) e BOPLA / Mass Assignment (API3)
```python
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class UpdateProfileRequest:
    """DTO explícito (allowlist) — impede mass assignment de campos como role ou is_admin."""
    display_name: str
    bio: Optional[str] = None

def update_profile(repo, current_user, target_user_id: str, req: UpdateProfileRequest) -> dict:
    # API1 (BOLA): validação estrita de ownership ou privilégio explícito
    if current_user.id != target_user_id and "admin:users:write" not in current_user.scopes:
        raise PermissionError("Forbidden: cannot modify another user's profile")

    user = repo.get_by_id_and_tenant(target_user_id, tenant_id=current_user.tenant_id)
    if not user:
        raise LookupError("User not found")

    user.display_name = req.display_name.strip()[:80]
    user.bio = (req.bio or "").strip()[:300]
    repo.save(user)

    # API3 (BOPLA saída): retornar apenas campos públicos explícitos
    return {"id": user.id, "display_name": user.display_name, "bio": user.bio}
```

### Exemplo 2: Proteção de Consumo de Recursos (API4) em Paginação
```python
MAX_PAGE_SIZE = 100

def list_orders(repo, current_user, page: int = 1, page_size: int = 20) -> dict:
    safe_page = max(1, page)
    safe_size = max(1, min(page_size, MAX_PAGE_SIZE))
    items, total = repo.list_by_tenant(
        tenant_id=current_user.tenant_id,
        offset=(safe_page - 1) * safe_size,
        limit=safe_size,
    )
    return {"items": items, "page": safe_page, "page_size": safe_size, "total": total}
```

## Métricas de Sucesso
- 100% dos endpoints com testes automatizados de BOLA (acesso cruzado entre tenants/usuários retorna `403`/`404`)
- 0 endpoints aceitando mass assignment de campos sensíveis
- 100% das rotas documentadas em inventário OpenAPI atualizado e com limites de paginação

## Referências
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/)
- [RFC 7807 — Problem Details for HTTP APIs](https://datatracker.ietf.org/doc/html/rfc7807)
