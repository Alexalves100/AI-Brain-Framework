# LLM & AI Agent Security Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Proteger sistemas baseados em LLMs, RAG e agentes autônomos contra o **OWASP Top 10 for LLM Applications**, cobrindo **Prompt Injection** (direta e indireta), vazamento de dados sensíveis (PII/segredos), **Excessive Agency** (controle estrito de ferramentas/MCP), validação de saídas (Output Handling), envenenamento de contexto/RAG e exfiltração de dados.

## Inputs
- System prompts, templates de prompt e pipelines de RAG
- Definições de ferramentas (MCP tools / function calling) e permissões dos agentes
- Entradas de usuários e documentos externos ingeridos pelo agente

## Outputs
- Política de guardrails de entrada e saída (`PromptShieldEngine` + `ToolSandbox`)
- Matriz de privilégios por ferramenta (Read-only vs Mutating vs Human-in-the-Loop)
- Relatório de auditoria OWASP LLM Top 10 e testes adversariais (red-teaming)

## Cobertura OWASP Top 10 for LLM Applications

| ID | Risco | Vetor em Agentes/MCP | Contramedida Obrigatória |
| :--- | :--- | :--- | :--- |
| **LLM01** | Prompt Injection (Direta & Indireta) | Instruções maliciosas em docs/e-mails/páginas web | Separar dados de instruções, `PromptShieldEngine`, nunca confiar em conteúdo externo como comando |
| **LLM02** | Sensitive Information Disclosure | Vazamento de PII, chaves ou system prompt na resposta | Redação de PII (LGPD) antes do prompt e na saída; nunca colocar segredos no system prompt |
| **LLM03** | Supply Chain (Modelos/Plugins) | Modelos ou servidores MCP comprometidos | Verificar origem/hash de modelos, pinar versões de MCP servers e skills |
| **LLM04** | Data and Model Poisoning | Documentos maliciosos injetados na base RAG | Validar proveniência de documentos, quarentena e revisão antes de indexar |
| **LLM05** | Improper Output Handling | Saída do LLM passada direto para `eval()`, SQL ou HTML | Tratar saída do LLM como **input não confiável**; validar schema, escapar HTML e parametrizar SQL |
| **LLM06** | Excessive Agency | Agente executando `DELETE`, pagamentos ou shell sem aprovação | Menor privilégio em tools, allowlist de ações, **Human-in-the-Loop (HITL)** para ações destrutivas |
| **LLM07** | System Prompt Leakage | Extração de regras internas via jailbreak | Não armazenar segredos ou lógica de autorização no prompt; autorização deve ser enforced em código |
| **LLM08** | Vector & Embedding Weaknesses | Vazamento cross-tenant em buscas vetoriais RAG | Filtrar por `tenant_id` e ACLs **antes** de retornar chunks do vector DB |
| **LLM09** | Misinformation / Hallucination | Agente inventando APIs, CVEs ou fatos | Grounding em fontes verificadas, citações obrigatórias e validação determinística (AST/testes) |
| **LLM10** | Unbounded Consumption | Loops infinitos de agente ou prompts gigantes | Budget de tokens, limite de iterações/chamadas de tool, timeout e rate limit por usuário |

## Invariantes
- **Saída de LLM é Untrusted Input:** Nunca passar resposta de modelo diretamente para `eval()`, `exec()`, `subprocess(..., shell=True)` ou SQL sem validação determinística.
- **Autorização em Código, Não em Prompt:** Regras de permissão nunca dependem de "por favor, não acesse dados de outros usuários" no prompt; devem ser impostas na camada de código/API.
- **Human-in-the-Loop (HITL):** Toda ação destrutiva, financeira ou de escrita externa irreversível exige confirmação explícita do usuário.
- **Isolamento de Contexto Multi-Tenant:** Buscas RAG e memória persistente devem aplicar filtro estrito de `tenant_id`.
- **Limites de Execução:** Todo agente deve operar com teto de tokens, teto de chamadas de ferramentas e timeout.

## Interfaces
- `framework/engines/prompt_shield.py` — `PromptShieldEngine` (`prompt_shield_scan` no MCP)
- `framework/governance/` — `ToolSandbox` e `InjectionDetector`
- `10-privacy-skill.md` & `61-owasp-api-security-skill.md`

## Quando Usar
- Ao criar ou integrar agentes, servidores MCP, pipelines RAG ou fluxos com function calling
- Ao revisar prompts de sistema e políticas de ferramentas expostas a LLMs

## Quando NÃO Usar
- Para sistemas determinísticos tradicionais sem componentes de IA/LLM

## Anti-Patterns
- ❌ Colocar API keys ou credenciais dentro do system prompt
- ❌ Conceder acesso irrestrito de shell/DB a um agente sem sandbox e sem HITL
- ❌ Usar saída de LLM diretamente em `eval()` ou query SQL concatenada
- ❌ Compartilhar o mesmo índice vetorial RAG entre tenants sem filtro de ACL

## Exemplos

### Exemplo 1: Pipeline Seguro com PromptShield + Sandbox de Ferramentas
```python
from framework.core.context import Context
from framework.engines.prompt_shield import PromptShieldEngine

def safe_agent_entry(user_prompt: str) -> str:
    shield = PromptShieldEngine()
    ctx = Context()
    ctx.set("prompt", user_prompt)
    ctx.set("action", "enforce")
    result = shield.run(ctx)

    if result.output.get("blocked"):
        raise PermissionError("Prompt bloqueado pelo PromptShieldEngine (alto risco detectado)")
    return result.output.get("sanitized_prompt", user_prompt)
```

### Exemplo 2: Política de Menor Privilégio para Tools MCP
```python
TOOL_POLICY = {
    "get_symbols_overview": {"mode": "read_only", "requires_hitl": False},
    "clean_code_audit": {"mode": "read_only", "requires_hitl": False},
    "apply_surgical_patch": {"mode": "write", "requires_hitl": True, "dry_run_first": True},
}
```

## Métricas de Sucesso
- 100% dos prompts externos passando por `PromptShieldEngine` antes do modelo
- 0 ferramentas destrutivas executadas sem confirmação explícita (HITL) ou sandbox
- 100% das buscas RAG com isolamento por `tenant_id` validado em teste

## Referências
- [OWASP Top 10 for Large Language Model Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
- [NIST AI Risk Management Framework (AI RMF 1.0)](https://www.nist.gov/itl/ai-risk-management-framework)
