# Compliance & Regulatory Controls Skill (SOC 2, ISO 27001, PCI-DSS, LGPD)

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Traduzir requisitos regulatórios e de certificação (**SOC 2 Type II**, **ISO/IEC 27001:2022**, **PCI-DSS v4.0** e **LGPD/GDPR**) em controles técnicos verificáveis, trilhas de auditoria automatizadas (*Compliance-as-Code*) e evidências contínuas de conformidade.

## Inputs
- Escopo regulatório do produto (B2B SaaS, pagamentos, dados de saúde, PII de cidadãos)
- Arquitetura do sistema, políticas de acesso, logs de auditoria e processos de mudança (CI/CD)

## Outputs
- Matriz de controles mapeados para requisitos técnicos e evidências automatizadas
- Política de retenção, segregação de funções (SoD) e trilha de auditoria imutável
- Checklist de prontidão para auditoria externa

## Mapeamento Rápido de Controles Técnicos

| Framework | Foco Principal | Controles Técnicos Obrigatórios |
| :--- | :--- | :--- |
| **SOC 2 (TSC)** | Segurança, Disponibilidade, Confidencialidade, Integridade, Privacidade | MFA obrigatório, PR review + CI checks (change management), audit logs imutáveis, backup testado, gestão de vulnerabilidades |
| **ISO 27001:2022** | SGSI / Gestão de Risco Contínua | Inventário de ativos, classificação de dados, controle de acesso baseado em papel (RBAC), revisão periódica de acessos, plano de continuidade |
| **PCI-DSS v4.0** | Dados de Cartão (PAN/CVV) | Tokenização (nunca armazenar CVV), segmentação de rede (CDE), TLS 1.2+, criptografia AES-256, WAF, rotação de chaves e scan trimestral ASV |
| **LGPD / GDPR** | Direitos do Titular de PII | Base legal explícita, minimização de dados, consentimento rastreável, exportação (portabilidade) e anonimização/exclusão sob demanda (DSAR) |

## Invariantes
- **Segregação de Funções (SoD):** Quem escreve o código não pode aprovar e fazer deploy em produção sozinho sem revisão independente.
- **Evidência Imutável:** Logs de acesso administrativo, mudanças de permissão e exclusão de dados devem ser *append-only* (WORM) com timestamp UTC.
- **Escopo PCI Mínimo:** Nunca trafegar ou persistir PAN/CVV em servidores próprios quando um provedor tokenizado (Stripe/Adyen) resolve o fluxo.
- **DSAR Automatizado:** Pedidos de exclusão/anonimização LGPD devem ser concluídos dentro do prazo legal sem quebrar integridade referencial.

## Interfaces
- `10-privacy-skill.md` — Privacidade e LGPD
- `21-governance-skill.md` & `63-threat-modeling-skill.md`

## Quando Usar
- Ao preparar produtos B2B/SaaS para auditorias SOC 2 / ISO 27001 ou integração com meios de pagamento
- Ao desenhar trilha de auditoria, retenção de logs e fluxos de privacidade

## Quando NÃO Usar
- Em protótipos descartáveis sem dados reais de usuários

## Anti-Patterns
- ❌ Coletar evidências manualmente em planilhas apenas uma semana antes da auditoria
- ❌ Armazenar números de cartão ou CVV em banco próprio ou logs de aplicação
- ❌ Conceder acesso `admin` permanente em produção sem aprovação temporária (JIT)

## Exemplos

### Exemplo 1: Evento de Auditoria Imutável (SOC 2 / ISO 27001)
```python
from datetime import datetime, timezone
import hashlib, json

def build_audit_event(actor_id: str, action: str, resource: str, prev_hash: str) -> dict:
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "actor_id": actor_id,
        "action": action,
        "resource": resource,
        "prev_hash": prev_hash,
    }
    canonical = json.dumps(event, sort_keys=True).encode("utf-8")
    event["integrity_hash"] = hashlib.sha256(canonical).hexdigest()
    return event
```

## Checklist Completo de Implementação e Auditoria

### Governança, Mudanças & Segregação de Funções (SOC 2 / ISO 27001)
- [ ] Configurar proteção de branch em `main`/`production`: mínimo 1 aprovação independente, checks de CI obrigatórios (testes + SAST/SCA) e bloqueio de force-push/bypass por admins.
- [ ] Exigir MFA resistente a phishing (WebAuthn/FIDO2) em 100% das contas de cloud, Git, CI/CD, banco de dados e painel administrativo.
- [ ] Implementar acesso *Just-in-Time* (JIT) com expiração automática (<= 4h) e justificativa registrada para qualquer elevação de privilégio em produção.
- [ ] Executar revisão trimestral automatizada de acessos (*User Access Review*) revogando contas inativas e permissões órfãs com evidência arquivada.

### Trilhas de Auditoria & Retenção (Compliance-as-Code)
- [ ] Registrar 100% das ações administrativas, autenticações, alterações de permissão e acessos a dados sensíveis em log estruturado com `timestamp` UTC, `actor_id`, `action`, `resource`, `result` e `correlation_id`.
- [ ] Armazenar logs de auditoria em repositório *append-only* / WORM (ex.: S3 Object Lock em modo Compliance) com retenção mínima de 365 dias (ou conforme exigência contratual/regulatória).
- [ ] Automatizar a coleta contínua de evidências (exports de políticas IAM, status de criptografia, resultados de backup restore e scans de vulnerabilidade) via pipeline agendado.

### Pagamentos & Escopo PCI-DSS v4.0
- [ ] Isolar completamente dados de cartão usando tokenização client-side (ex.: Stripe Elements / Adyen Drop-in) garantindo que PAN e CVV nunca trafeguem nem sejam persistidos em servidores ou logs próprios.
- [ ] Validar que TLS 1.2+ (preferencialmente 1.3) e criptografia em repouso (AES-256 com rotação de chaves via KMS) estão ativos em todos os bancos, backups e filas.
- [ ] Manter inventário atualizado de scripts client-side (PCI-DSS v4.0 req. 6.4.3 / 11.6.1) com SRI/CSP em páginas de checkout.

### Privacidade & Direitos do Titular (LGPD / GDPR)
- [ ] Mapear base legal, finalidade e prazo de retenção para cada categoria de PII no Registro de Operações de Tratamento (ROPA).
- [ ] Implementar fluxo automatizado de DSAR (exportação/portabilidade e anonimização/exclusão) cobrindo banco primário, réplicas, caches, índices de busca e data warehouse dentro do prazo legal.

## Antes vs Depois (Inseguro vs Sênior)

### Inseguro (Sem SoD, Logs Mutáveis e Vazamento de PII/PAN)
```yaml
# .github/workflows/deploy.yml — VULNERÁVEL
on:
  push:
    branches: [main] # Permite push direto sem PR ou revisão independente
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: ./deploy.sh --env prod # Sem aprovação, sem evidência imutável
```
```python
# Logging inseguro em produção — VIOLAÇÃO PCI-DSS e LGPD
logger.info(f"Pagamento processado: cpf={user.cpf} card={payload['card_number']} cvv={payload['cvv']}")
```

### Sênior (Compliance-as-Code + WORM Audit + Zero PAN em Logs)
```yaml
# .github/workflows/deploy.yml — CONFORME SOC 2 / ISO 27001
on:
  push:
    branches: [main] # Branch protegida: exige PR aprovado por terceiro + CI verde
jobs:
  security-gates:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pytest && pip-audit && gitleaks detect --no-git
  deploy-prod:
    needs: security-gates
    environment: production # Exige aprovação manual de Release Reviewer (SoD)
    runs-on: ubuntu-latest
    steps:
      - run: ./deploy.sh --env prod --record-audit-artifact
```
```python
# Logging sanitizado e conforme PCI-DSS v4.0 + LGPD
logger.info(
    "payment_processed",
    extra={
        "actor_id": user.id,
        "payment_token_ref": payload["psp_token_id"], # Apenas token opaco do PSP
        "last4": payload["card_last4"],
        "result": "approved",
    },
)
```

## Casos Reais e Cenários de Produção

### Cenário 1: Não Conformidade Crítica em Auditoria SOC 2 Type II por "Self-Merge"
- **Sintoma:** Durante a janela de observação de 6 meses do SOC 2 Type II, o auditor amostrou 25 PRs e encontrou 3 hotfixes mesclados pelo próprio autor usando permissão de administrador do repositório.
- **Causa Raiz:** A proteção de branch do GitHub não tinha a opção *"Do not allow bypassing the above settings"* habilitada para administradores, permitindo self-merge em incidentes.
- **Resolução Exata:** Ativado bloqueio de bypass inclusive para administradores, criado processo documentado de *break-glass* com aprovação pós-incidente obrigatória em até 24h e monitoramento automatizado diário de drift nas configurações do repositório.

### Cenário 2: Vazamento de Escopo PCI-DSS por Logs de Exceção HTTP
- **Sintoma:** Embora o produto usasse um gateway tokenizado, um middleware de observabilidade gravava o corpo completo de requisições `HTTP 500` no Datadog, capturando payloads de teste e de um endpoint legado que ainda recebia números de cartão.
- **Causa Raiz:** Ausência de redação (*scrubbing*) na camada de logging/APM e manutenção de endpoint legado fora do fluxo tokenizado.
- **Resolução Exata:** Descomissionamento imediato do endpoint legado, expurgo certificado dos logs afetados no provedor de observabilidade, implementação de redação automática por regex/Luhn no pipeline de logs e inclusão de teste de regressão que falha se qualquer padrão de PAN/CVV aparecer nos logs.

## Edge Cases e Armadilhas Críticas

1. **DSAR (Exclusão LGPD) vs Integridade de Backups e Logs Imutáveis:** Excluir um usuário no banco primário não remove seus dados de snapshots históricos (backups de 30 dias) nem de logs WORM. *Mitigação:* usar *crypto-shredding* (criptografar PII por chave individual do titular e destruir a chave) ou manter tabela de supressão reaplicada automaticamente em qualquer restore de backup.
2. **Drift de Configuração Após Auditoria:** Controles configurados manualmente (buckets privados, MFA, branch protection) sofrem drift semanas depois. *Mitigação:* aplicar *Compliance-as-Code* com verificação contínua (AWS Config, OPA/Conftest, Terraform drift detection) e alertas em tempo real.
3. **Retenção Excessiva de Dados ("Guardar Tudo Para Sempre"):** Reter logs com PII indefinidamente viola o princípio de minimização da LGPD/GDPR, mesmo quando o objetivo é segurança. *Mitigação:* separar dados operacionais/PII de logs de auditoria usando IDs pseudonimizados e configurar políticas automáticas de TTL/expurgo.
4. **Terceiros e Subprocessadores Fora do Inventário:** Adicionar um novo SaaS (analytics, LLM externo, CRM) que recebe PII sem DPA assinado ou revisão de segurança quebra ISO 27001 e LGPD. *Mitigação:* exigir gate de *Vendor Risk Assessment* antes de liberar egress/integração para novos domínios externos.
5. **Testes de Restore Nunca Executados:** Ter backups diários configurados não satisfaz SOC 2 (Availability) se a restauração nunca foi testada. *Mitigação:* automatizar restore mensal em ambiente isolado validando integridade dos dados e RTO/RPO, arquivando o relatório como evidência.

## Métricas de Sucesso
- 100% dos merges em `main` com revisão independente registrada
- 100% das ações administrativas registradas em audit log com retenção >= 365 dias
- 0 dados de cartão (PAN/CVV) fora de escopo tokenizado

## Referências
- [AICPA SOC 2 Trust Services Criteria](https://www.aicpa-cima.com/)
- [PCI Security Standards Council — PCI-DSS v4.0](https://www.pcisecuritystandards.org/)
