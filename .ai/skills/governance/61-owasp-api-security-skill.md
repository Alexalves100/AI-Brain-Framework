# OWASP API Security Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Checklist Completo de Implementação e Auditoria

### Camada de Autorização e Identidade (API1, API2, API5)
- [ ] **Ownership em Toda Query:** Todas as queries de leitura, atualização e exclusão filtram explicitamente por `tenant_id` e/ou `owner_id` derivados exclusivamente do token validado (nunca de headers ou body).
- [ ] **Deny-by-Default Global:** Middleware ou policy engine rejeita por padrão (`403 Forbidden`) qualquer rota sem decorator/política de autorização explícita.
- [ ] **Validação Rigorosa de JWT:** Verificar `alg` em allowlist fixa (`RS256`/`EdDSA`), `iss`, `aud`, `exp`, `nbf` e revogação (`jti` / token version) em operações sensíveis.
- [ ] **Separação de Privilégios (BFLA):** Endpoints administrativos (`/admin/*`, `DELETE`, `PATCH` de status) validam scopes/roles distintos e exigem MFA ou reautenticação recente.

### Camada de Dados e Payloads (API3, API8)
- [ ] **DTOs Estritos de Entrada (Allowlist):** Schemas Pydantic/Zod/JSON Schema configurados com `extra="forbid"` (ou strip explícito), bloqueando mass assignment de campos como `role`, `is_admin`, `tenant_id` e `plan`.
- [ ] **DTOs Estritos de Saída:** Respostas serializam apenas campos permitidos; modelos ORM nunca são retornados diretamente.
- [ ] **CORS e Headers Hardened:** `Access-Control-Allow-Origin` com lista explícita de origens confiáveis; respostas de erro seguem RFC 7807 sem stack traces, queries SQL ou versões internas.

### Camada de Recursos, Fluxos e Integrações (API4, API6, API7, API9, API10)
- [ ] **Limites de Consumo:** Paginação com teto rígido (`page_size <= 100`), limite de tamanho de body (`Content-Length`), timeouts de upstream e limite de profundidade/complexidade em GraphQL.
- [ ] **Proteção de Fluxos Sensíveis:** Endpoints de checkout, cupons, convites e reset de senha possuem rate limit comportamental, `Idempotency-Key` e proteção contra enumeração.
- [ ] **Defesa Contra SSRF:** Qualquer URL fornecida pelo usuário valida esquema (`https`), resolve DNS antes da requisição e bloqueia ranges privados/link-local (`127.0.0.0/8`, `10.0.0.0/8`, `169.254.169.254`, `::1`, `fc00::/7`).
- [ ] **Inventário e Depreciação:** Todas as rotas ativas constam na especificação OpenAPI versionada; versões antigas usam headers `Deprecation`/`Sunset` e têm data de desligamento.
- [ ] **Consumo Seguro de Terceiros:** Respostas de APIs externas são validadas por schema estrito, com timeout, circuit breaker e sanitização antes de persistência.

## Antes vs Depois (Inseguro vs Sênior)

### ❌ Antes (Vulnerável a BOLA, Mass Assignment e Vazamento de Campos)
```python
@app.patch("/api/v1/orders/{order_id}")
def update_order(order_id: int, payload: dict, current_user=Depends(get_user)):
    # API1 (BOLA): busca apenas por ID sequencial sem validar tenant/dono
    order = db.query(Order).filter(Order.id == order_id).first()
    # API3 (BOPLA): mass assignment permite alterar status="paid" ou discount=100
    for key, value in payload.items():
        setattr(order, key, value)
    db.commit()
    # API3 (Vazamento): retorna objeto ORM inteiro (inclui internal_cost, fraud_score)
    return order.__dict__
```

### ✅ Depois (Sênior — Isolamento Multi-Tenant, DTO Allowlist e Resposta Controlada)
```python
from pydantic import BaseModel, ConfigDict, Field

class UpdateOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shipping_address: str = Field(min_length=5, max_length=200)
    delivery_notes: str | None = Field(default=None, max_length=300)

@app.patch("/api/v2/orders/{order_id}")
def update_order(order_id: str, req: UpdateOrderRequest, current_user=Depends(require_scope("orders:write"))):
    # API1: filtro obrigatório por tenant_id e owner_id na própria query
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.tenant_id == current_user.tenant_id,
        Order.customer_id == current_user.id,
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.shipping_address = req.shipping_address.strip()
    order.delivery_notes = req.delivery_notes.strip() if req.delivery_notes else None
    db.commit()
    return {"id": order.id, "status": order.status, "shipping_address": order.shipping_address}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Vazamento Cross-Tenant via BOLA em Endpoint de Exportação Assíncrona
- **Sintoma:** Um cliente B2B reportou que ao alterar o parâmetro `export_id` na rota `GET /api/v1/exports/{export_id}/download`, conseguiu baixar relatórios financeiros de outra empresa.
- **Causa Raiz:** O endpoint de criação (`POST /exports`) validava `tenant_id`, mas o endpoint de download confiava que o `export_id` era "difícil de adivinhar" e omitiu a checagem de ownership ao gerar a URL assinada do S3.
- **Resolução:**
  1. Adicionada cláusula obrigatória `WHERE id = :export_id AND tenant_id = :tenant_id` na camada de repositório (impossibilitando query sem tenant).
  2. Migrados IDs sequenciais para UUIDv4/ULID e reduzido TTL das presigned URLs para 60 segundos.
  3. Criado teste de regressão automatizado (`test_cross_tenant_export_download_returns_404`) no CI.

### Cenário 2: Indisponibilidade (DoS) por GraphQL Batching e Deep Nesting (API4)
- **Sintoma:** Picos súbitos de CPU (100%) e OOMKill nos pods da API sem aumento proporcional no número de requisições HTTP registradas pelo rate limiter de borda.
- **Causa Raiz:** Um único `POST /graphql` enviava um array com 50 queries em batch, cada uma com 8 níveis de aninhamento (`user -> orders -> items -> product -> reviews -> author...`), gerando mais de 40.000 queries SQL (N+1) por request.
- **Resolução:**
  1. Habilitados `max_depth=5`, `max_complexity=250` e desabilitado query batching arbitrário (máximo 5 operações por request).
  2. Implementado DataLoader para eliminar N+1 e rate limiting baseado em custo de query (query cost) no API Gateway.
  3. Introduzidas Persisted Queries (allowlist de hashes) para clientes oficiais em produção.

## Edge Cases e Armadilhas Críticas
1. **Diferença entre `403` e `404` (Oracle de Existência):** Retornar `403` quando o objeto existe em outro tenant e `404` quando não existe permite enumerar IDs válidos. Para recursos multi-tenant, retorne `404 Not Found` consistentemente quando o registro não pertence ao tenant atual.
2. **SSRF via Redirect HTTP e DNS Rebinding (API7):** Validar a URL inicial não basta se o servidor externo responder `302 Found` para `http://169.254.169.254/latest/meta-data/` ou usar DNS com TTL=0 que alterna para IP interno. Desabilite redirects automáticos (`allow_redirects=False`) e valide o IP resolvido no próprio socket/transport.
3. **HTTP Parameter Pollution (HPP) e Method Override:** Proxies e frameworks podem aceitar `?user_id=1&user_id=2` (WAF lê o primeiro, app lê o último) ou headers `X-HTTP-Method-Override: DELETE` que burlam regras de BFLA no gateway. Rejeite parâmetros duplicados e desative method override.
4. **Shadow/Zombie APIs em Staging e Versões Antigas (API9):** Endpoints `/v1/legacy` ou `/internal/debug` esquecidos atrás do mesmo ingress frequentemente não têm o novo middleware de autenticação. Exija inventário automatizado comparando rotas registradas no runtime contra o OpenAPI oficial.
5. **Race Condition em Fluxos de Negócio (API6):** Aplicar um cupom de uso único ou sacar saldo com 20 requisições simultâneas pode burlar checagens `if not used:` sem lock. Use `SELECT ... FOR UPDATE`, constraints `UNIQUE` no banco e `Idempotency-Key` atômica.
6. **Vazamento em Respostas de Erro de Validação:** Bibliotecas de validação podem ecoar o payload inteiro ou revelar nomes de colunas/enums internos. Sanitize mensagens de erro de schema antes de enviá-las ao cliente.

## Métricas de Sucesso
- 100% dos endpoints com testes automatizados de BOLA (acesso cruzado entre tenants/usuários retorna `403`/`404`)
- 0 endpoints aceitando mass assignment de campos sensíveis
- 100% das rotas documentadas em inventário OpenAPI atualizado e com limites de paginação

## Referências
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/)
- [RFC 7807 — Problem Details for HTTP APIs](https://datatracker.ietf.org/doc/html/rfc7807)
