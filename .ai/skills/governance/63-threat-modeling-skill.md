# Threat Modeling Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Conduzir modelagem de ameaças estruturada (**STRIDE**, **PASTA** e **Attack Trees**) durante a fase de design arquitetural e antes de mudanças críticas, identificando fronteiras de confiança (*Trust Boundaries*), ativos sensíveis, superfícies de ataque e contramedidas verificáveis antes da escrita do código.

## Inputs
- Diagramas de arquitetura e Data Flow Diagrams (DFD)
- Especificação funcional, fluxos de autenticação, integrações externas e classificação de dados (PII, financeiros, segredos)
- ADRs (Architecture Decision Records) relevantes

## Outputs
- Data Flow Diagram (DFD) anotado com Trust Boundaries
- Matriz STRIDE por componente/fluxo com classificação de risco (Probabilidade × Impacto)
- Lista priorizada de contramedidas vinculadas a requisitos de implementação e testes de segurança

## Metodologia STRIDE

| Letra | Ameaça | Propriedade Violada | Pergunta-Chave | Contramedida Padrão |
| :--- | :--- | :--- | :--- | :--- |
| **S** | Spoofing | Autenticação | Alguém pode se passar por outro usuário/serviço? | MFA, mTLS, JWT assinado, OIDC |
| **T** | Tampering | Integridade | Dados em trânsito ou repouso podem ser adulterados? | TLS 1.3, HMAC/assinaturas, AEAD, validação server-side |
| **R** | Repudiation | Não-repúdio | Um ator pode negar ter executado uma ação? | Audit logs imutáveis (WORM), timestamps UTC, correlation IDs |
| **I** | Information Disclosure | Confidencialidade | Dados sensíveis podem vazar em logs, erros ou storage? | Criptografia, mascaramento de PII, RBAC/ABAC, least privilege |
| **D** | Denial of Service | Disponibilidade | Um atacante pode exaurir CPU, memória, disco ou cota? | Rate limiting, timeouts, circuit breakers, quotas por tenant |
| **E** | Elevation of Privilege | Autorização | Um usuário comum pode executar ações de admin? | Deny-by-default, validação de scopes/roles, sandboxing |

## As 4 Perguntas Fundamentais (Adam Shostack)
1. **O que estamos construindo?** (Escopo, DFD, ativos, trust boundaries)
2. **O que pode dar errado?** (STRIDE aplicado a cada fluxo que cruza uma trust boundary)
3. **O que vamos fazer a respeito?** (Mitigar, eliminar, transferir ou aceitar formalmente com aprovação)
4. **Fizemos um bom trabalho?** (Revisão por pares, validação por testes de segurança e atualização contínua)

## Invariantes
- **Shift-Left Obrigatório:** Toda nova engine, API pública, fluxo de pagamento ou integração com LLM DEVE ter um Threat Model aprovado antes do merge em `main`.
- **Trust Boundaries Explícitas:** Todo cruzamento de fronteira (Internet → API, API → DB, Agente → Tool, Tenant A → Tenant B) exige validação e controle de acesso explícitos.
- **Risco Aceito Exige Dono:** Nenhuma ameaça `High` ou `Critical` pode ser aceita sem aprovação formal documentada (ADR/exceção com data de expiração).

## Interfaces
- `13-architecture-skill.md` — Decisões arquiteturais e ADRs
- `09-security-skill.md` & `24-security-auditor.md` — Execução de auditoria
- `61-owasp-api-security-skill.md` & `67-llm-agent-security-skill.md` — Ameaças específicas de API e IA

## Quando Usar
- Antes de implementar novos módulos, serviços, integrações externas ou pipelines de IA
- Ao alterar mecanismos de autenticação, multi-tenancy, armazenamento de PII ou execução de código

## Quando NÃO Usar
- Em refatorações cosméticas internas que não alteram fluxos de dados, permissões ou superfície de ataque

## Anti-Patterns
- ❌ Fazer threat modeling apenas após o sistema estar em produção
- ❌ Listar ameaças genéricas ("hacker invade o servidor") sem vincular a um componente/fluxo específico do DFD
- ❌ Gerar relatório e nunca transformar as mitigações em tarefas/testes rastreáveis

## Exemplos

### Exemplo 1: DFD Simplificado com Trust Boundaries (Mermaid)
```mermaid
flowchart LR
    U[Usuário / Browser] -->|HTTPS + JWT| GW[API Gateway]
    subgraph TrustBoundary_Internal["Zona Interna (VPC Privada)"]
        GW -->|mTLS| API[Orchestrator API]
        API -->|Parameterized SQL| DB[(PostgreSQL)]
        API -->|Scoped Token| LLM[LLM / Tool Sandbox]
    end
```

### Exemplo 2: Registro Estruturado de Ameaça (Matriz STRIDE)
```yaml
threat_id: TM-001
component: "API Gateway -> Orchestrator API"
stride_category: "Elevation of Privilege (E)"
scenario: "Usuário manipula header X-Tenant-ID para acessar dados de outro tenant."
likelihood: High
impact: Critical
mitigation: "Ignorar X-Tenant-ID externo; derivar tenant_id exclusivamente do claim assinado no JWT."
verification: "Teste automatizado test_cross_tenant_isolation_returns_403"
status: Mitigated
```

## Métricas de Sucesso
- 100% das features críticas com Threat Model documentado antes da implementação
- 100% das ameaças `Critical/High` mitigadas com teste automatizado vinculado
- Revisão trimestral do Threat Model após incidentes ou mudanças arquiteturais

## Referências
- [OWASP Threat Modeling Process](https://owasp.org/www-community/Threat_Modeling_Process)
- [Adam Shostack — Threat Modeling: Designing for Security](https://shostack.org/books/threat-modeling-book)
