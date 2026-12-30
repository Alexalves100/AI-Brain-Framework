# Threat Modeling Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Checklist Completo de Implementação e Auditoria

### Fase 1: Escopo e Modelagem do Sistema (DFD)
- [ ] **Inventário de Ativos Críticos:** Classificar dados manipulados (PII, credenciais, tokens, dados financeiros, propriedade intelectual) e seu nível de sensibilidade.
- [ ] **Mapeamento de Atores e Privilégios:** Listar todos os atores humanos e de máquina (usuários anônimos, autenticados, admins, serviços internos, webhooks, LLMs/agentes).
- [ ] **DFD com Trust Boundaries:** Desenhar todos os fluxos de dados (entrada, processamento, armazenamento, saída) marcando explicitamente cada fronteira de confiança cruzada.
- [ ] **Superfície de Entrada e Saída:** Catalogar APIs, filas, webhooks, uploads, integrações externas e canais administrativos.

### Fase 2: Identificação e Priorização de Ameaças (STRIDE)
- [ ] **STRIDE por Fluxo de Fronteira:** Aplicar S, T, R, I, D e E em cada seta do DFD que atravessa uma trust boundary.
- [ ] **Cadeias de Ataque (Attack Trees):** Avaliar combinações de falhas médias que, encadeadas, resultam em impacto crítico (ex.: SSRF + IMDS → roubo de credenciais IAM).
- [ ] **Ameaças Multi-Tenant e Abuso de Negócio:** Incluir cenários de isolamento entre tenants, race conditions, automação abusiva e prompt injection (quando houver IA).
- [ ] **Classificação de Risco Consistente:** Pontuar Probabilidade × Impacto com critérios objetivos e definir prioridade de remediação.

### Fase 3: Mitigação, Rastreabilidade e Governança
- [ ] **Contramedidas Vinculadas a Issues/ADRs:** Toda ameaça `Critical` ou `High` gera requisito técnico concreto e ticket rastreável antes do desenvolvimento.
- [ ] **Testes de Segurança Derivados:** Cada mitigação crítica possui um teste automatizado correspondente (unitário, integração ou segurança) que comprova o bloqueio do vetor.
- [ ] **Aceitação Formal de Risco Residual:** Qualquer risco não mitigado possui dono nomeado, justificativa de negócio e data de expiração (máximo 90 dias).
- [ ] **Revisão Contínua (Living Document):** Threat Model versionado no Git junto ao código e revisado a cada mudança arquitetural relevante ou incidente.

## Antes vs Depois (Inseguro vs Sênior)

### ❌ Antes (Ameaça Genérica, Sem Fronteira, Sem Verificação)
```yaml
# Documento solto em wiki desatualizada
threat: "Um hacker pode invadir a API e roubar dados do banco."
risk: Alto
mitigation: "Usar boas práticas de segurança e HTTPS."
```

### ✅ Depois (Sênior — Ameaça Rastreada ao DFD, STRIDE, Contramedida e Teste)
```yaml
threat_id: TM-2026-014
dfd_edge: "Webhook Receiver (DMZ) -> Billing Worker (VPC Privada)"
trust_boundary: "Internet Pública -> Zona Interna de Processamento"
asset: "Estado de faturamento e créditos de tenant"
stride: ["Spoofing (S)", "Tampering (T)", "Repudiation (R)"]
attack_scenario: >
  Atacante envia POST forjado para /webhooks/stripe simulando evento
  invoice.paid para liberar plano pago sem pagamento real, ou reenvia
  um payload legítimo capturado (replay attack).
likelihood: High
impact: Critical
mitigations:
  - "Validar assinatura HMAC-SHA256 com comparação em tempo constante (hmac.compare_digest)."
  - "Rejeitar eventos com timestamp fora da janela de tolerância de 5 minutos."
  - "Persistir event_id em tabela com constraint UNIQUE para garantir idempotência."
  - "Registrar audit log imutável com event_id, source_ip e resultado da verificação."
verification_tests:
  - "tests/security/test_webhook_signature.py::test_forged_signature_returns_401"
  - "tests/security/test_webhook_signature.py::test_replayed_event_id_is_ignored"
owner: "billing-squad"
status: Mitigated
```

## Casos Reais e Cenários de Produção

### Cenário 1: Escalação de Privilégio em Pipeline de Agentes LLM Não Modelado
- **Sintoma:** Durante um teste red-team antes do lançamento, um documento PDF malicioso enviado por um usuário comum induziu o agente de resumo a invocar uma tool interna que listava registros de outros tenants.
- **Causa Raiz:** O design inicial tratou o LLM como um componente "interno confiável" dentro da mesma trust boundary da API, sem modelar que o conteúdo processado pelo LLM vem de fonte não confiável (Indirect Prompt Injection → Elevation of Privilege).
- **Resolução:**
  1. Redesenho do DFD colocando o LLM e seus inputs externos fora da trust boundary de autorização.
  2. Aplicado princípio do menor privilégio nas tools: cada tool passou a exigir o `tenant_id` do contexto autenticado (fora do controle do prompt) e escopo somente leitura.
  3. Adicionados testes de prompt injection e política de human-in-the-loop para ações destrutivas.

### Cenário 2: Roubo de Credenciais Cloud via Encadeamento de SSRF + IMDSv1
- **Sintoma:** Uma feature simples de "importar avatar por URL" permitiu que um pesquisador de bug bounty obtivesse credenciais temporárias da role IAM do cluster em produção.
- **Causa Raiz:** O Threat Model avaliou a feature isoladamente como "baixo risco (apenas imagem)" e ignorou que o pod tinha acesso de rede ao endpoint de metadata `169.254.169.254` (IMDSv1) e uma IAM Role excessivamente permissiva.
- **Resolução:**
  1. Forçado IMDSv2 (exigindo token via `PUT` com `hop-limit=1`) e bloqueado egress para `169.254.169.254` via `NetworkPolicy`.
  2. Isolado o fetcher de imagens em um serviço dedicado sem credenciais cloud e com allowlist de MIME/IPs públicos.
  3. Atualizado o template de Threat Modeling para incluir checagem obrigatória de egress e metadata em qualquer feature que aceite URLs.

## Edge Cases e Armadilhas Críticas
1. **Esquecer Trust Boundaries Internas (Flat Network):** Assumir que "tudo dentro da VPC é confiável" ignora movimento lateral. Serviços com níveis de sensibilidade distintos (ex.: frontend público vs serviço de pagamentos) devem ter fronteiras explícitas (mTLS, tokens escopados).
2. **Ignorar Canais Assíncronos (Filas, Cron, Webhooks, Backups):** Times modelam apenas APIs HTTP síncronas e esquecem mensagens envenenadas em SQS/Kafka, jobs batch com permissão de superusuário e dumps de banco em buckets S3.
3. **Modelar o "Sistema Ideal" em Vez do Sistema Real:** O DFD feito no slide de arquitetura raramente reflete proxies, caches compartilhados, feature flags de debug ou scripts operacionais. Valide o DFD contra a infraestrutura real (IaC/rotas).
4. **Subestimar Denial of Wallet (DoW) em Cloud e IA:** Em arquiteturas serverless ou baseadas em LLM, um atacante não derruba o servidor — ele explode a fatura de API/compute. Inclua custo financeiro no critério de impacto de DoS (`D`).
5. **Tratar Threat Modeling como Evento Único (Waterfall):** Uma única mudança de requisito (ex.: adicionar upload de CSV ou SSO) pode introduzir novas fronteiras. Faça mini threat models incrementais (15–30 min) diretamente no PR/RFC.
6. **Ausência de Critério de Repúdio (R) em Ações Administrativas:** Sem logs imutáveis vinculando `actor_id`, `impersonated_user`, `before/after` e `request_id`, investigações forenses pós-incidente ficam inviáveis.

## Métricas de Sucesso
- 100% das features críticas com Threat Model documentado antes da implementação
- 100% das ameaças `Critical/High` mitigadas com teste automatizado vinculado
- Revisão trimestral do Threat Model após incidentes ou mudanças arquiteturais

## Referências
- [OWASP Threat Modeling Process](https://owasp.org/www-community/Threat_Modeling_Process)
- [Adam Shostack — Threat Modeling: Designing for Security](https://shostack.org/books/threat-modeling-book)
