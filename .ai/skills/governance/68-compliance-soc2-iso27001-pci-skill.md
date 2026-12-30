# Compliance & Regulatory Controls Skill (SOC 2, ISO 27001, PCI-DSS, LGPD)

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Métricas de Sucesso
- 100% dos merges em `main` com revisão independente registrada
- 100% das ações administrativas registradas em audit log com retenção >= 365 dias
- 0 dados de cartão (PAN/CVV) fora de escopo tokenizado

## Referências
- [AICPA SOC 2 Trust Services Criteria](https://www.aicpa-cima.com/)
- [PCI Security Standards Council — PCI-DSS v4.0](https://www.pcisecuritystandards.org/)
