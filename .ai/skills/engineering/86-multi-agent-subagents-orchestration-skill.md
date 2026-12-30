# Multi-Agent & Subagents Orchestration Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar e governar sistemas **Multi-Agente e Subagentes** com delegação estruturada, isolamento de contexto, *handoffs* determinísticos, roteamento inteligente de modelos (custo × capacidade), execução paralela em DAG e guardrails contra loops infinitos e estouro de tokens.

## Inputs
- Objetivo composto que exige múltiplas especialidades ou paralelismo (pesquisa, código, revisão, testes)
- Orçamento de tokens/custo, limites de latência e permissões de ferramentas por papel

## Outputs
- Topologia de agentes (Supervisor/Orchestrator, DAG paralelo, Pipeline sequencial ou Swarm)
- Contrato de entrada/saída de cada subagente (prompt, escopo, ferramentas permitidas, critério de conclusão)
- Política de roteamento de modelos (modelo leve para triagem/extração; modelo forte para arquitetura/raciocínio complexo)

## Padrões de Orquestração

| Padrão | Quando Usar | Exemplo |
| :--- | :--- | :--- |
| **Orchestrator + Subagents** | Tarefa principal delega subtarefas independentes em paralelo | Extração de múltiplos chunks, revisão multi-ângulo (segurança + performance + testes) |
| **DAG Pipeline** | Etapas com dependências explícitas e rollback transacional | `DAGOrchestrator` (`Analyzer → Planner → Executor → Tester`) |
| **Model Routing (Cascading)** | Otimizar custo e latência sem perder qualidade | Modelo rápido/barato para classificação/busca; modelo avançado para síntese/código crítico |
| **Handoff Estruturado** | Transferir controle entre especialistas com estado mínimo | Passar JSON estruturado + links de evidência em vez do histórico inteiro |

## Invariantes
- **Isolamento de Contexto:** Subagentes recebem apenas o contexto necessário para sua subtarefa (evita poluição de janela e reduz tokens).
- **Limite de Iterações e Profundidade:** Todo loop de agente deve ter `max_steps`, `max_depth` de subagentes e `token_budget` explícitos.
- **Menor Privilégio por Papel:** Subagentes de pesquisa/auditoria recebem apenas ferramentas *read-only*; escrita fica restrita ao executor.
- **Critério de Conclusão Explícito:** Todo brief de subagente deve definir exatamente o formato de retorno e quando parar.

## Interfaces
- `AGENTS.md` & `.ai/HIERARCHY.md` & `.ai/EXECUTION_FLOW.md`
- `framework/core/` (`DAGOrchestrator`, `Context`) & `67-llm-agent-security-skill.md`

## Quando Usar
- Quando o trabalho se divide em frentes independentes paralelizáveis ou exige papéis especializados com permissões distintas

## Quando NÃO Usar
- Para tarefas simples de 1–2 passos onde um único agente resolve mais rápido e barato

## Anti-Patterns
- ❌ Criar 10 subagentes para uma tarefa trivial que uma única chamada resolve
- ❌ Passar o histórico bruto completo de 100k tokens para cada subagente
- ❌ Permitir delegação recursiva ilimitada (subagente criando subagente sem `max_depth`)

## Exemplos

### Exemplo 1: Política de Roteamento e Limites de Subagentes
```python
SUBAGENT_POLICY = {
    "researcher": {"model": "flash", "tools": ["read", "search"], "max_steps": 10},
    "architect":  {"model": "pro",   "tools": ["read", "graph"],  "max_steps": 15},
    "executor":   {"model": "pro",   "tools": ["read", "write", "test"], "max_steps": 25},
}
```

## Checklist Completo de Implementação e Auditoria

### Arquitetura e Topologia
- [ ] Definir explicitamente o padrão de orquestração (Orchestrator+Subagents, DAG, Pipeline ou Swarm) antes de escrever código de prompt.
- [ ] Mapear dependências entre subtarefas em um DAG acíclico, garantindo que frentes independentes rodem em paralelo (`fan-out / fan-in`).
- [ ] Estabelecer `max_depth` (ex.: `<= 2`) e `max_steps` por papel para impedir delegação recursiva infinita.
- [ ] Definir política de roteamento de modelos (cascading): modelos rápidos/baratos para triagem/extração e modelos fortes apenas para síntese/decisão crítica.

### Contratos, Contexto e Segurança
- [ ] Padronizar contratos de entrada e saída de cada subagente em JSON Schema / Pydantic com validação estrita no handoff.
- [ ] Aplicar isolamento de contexto: enviar apenas o recorte mínimo necessário + ponteiros/IDs de artefatos em vez do histórico completo da conversa.
- [ ] Aplicar princípio do menor privilégio nas ferramentas: agentes de pesquisa/revisão com acesso estritamente *read-only*; mutações restritas ao executor.
- [ ] Implementar `token_budget` e `cost_budget_usd` por execução raiz, propagando o saldo restante para os subagentes filhos.

### Resiliência, Observabilidade e Produção
- [ ] Propagar `trace_id` e `parent_span_id` (OpenTelemetry) entre orquestrador e todos os subagentes para reconstruir a árvore completa de chamadas.
- [ ] Configurar timeouts individuais por subagente, retry com *exponential backoff* apenas para erros transitórios (429/5xx) e *circuit breaker* por provedor.
- [ ] Implementar política de falha parcial no *fan-in* (ex.: continuar se >= 80% das fontes responderem, ou abortar com rollback se etapa crítica falhar).
- [ ] Persistir checkpoints de estado entre nós do DAG para permitir retomada (*resume*) sem reexecutar etapas já concluídas e pagas.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Orquestração Acoplada, Sem Limites e Histórico Inteiro)
```python
def run_agent(task, full_chat_history):
    # Passa 80k tokens de histórico bruto para cada subagente e usa modelo caro para tudo
    research = call_llm(model="pro", prompt=f"{full_chat_history}\nPesquise: {task}", tools=ALL_TOOLS)
    while "DONE" not in research:
        # Loop sem max_steps, sem timeout e sem budget de tokens
        research = call_llm(model="pro", prompt=research, tools=ALL_TOOLS)
    return call_llm(model="pro", prompt=f"Implemente com base em: {research}", tools=ALL_TOOLS)
```

### ✅ Sênior (DAG Paralelo, Contrato Tipado, Menor Privilégio e Budget Propagado)
```python
from pydantic import BaseModel

class HandoffArtifact(BaseModel):
    summary: str
    evidence_paths: list[str]
    confidence: float

async def orchestrate(task_id: str, brief: str, budget_tokens: int = 40_000):
    # Fan-out paralelo com modelo leve e ferramentas estritamente read-only
    sec_task = run_subagent(
        role="security_auditor", model="flash", tools=["read", "grep"],
        prompt=f"Analise vulnerabilidades em: {brief}",
        output_schema=HandoffArtifact, max_steps=8, max_depth=1,
        token_budget=budget_tokens // 4, timeout_s=30, trace_id=task_id,
    )
    perf_task = run_subagent(
        role="perf_auditor", model="flash", tools=["read", "grep"],
        prompt=f"Analise gargalos em: {brief}",
        output_schema=HandoffArtifact, max_steps=8, max_depth=1,
        token_budget=budget_tokens // 4, timeout_s=30, trace_id=task_id,
    )
    sec_res, perf_res = await asyncio.gather(sec_task, perf_task, return_exceptions=True)

    # Fan-in: modelo forte recebe apenas artefatos estruturados, nunca histórico bruto
    return await run_subagent(
        role="executor", model="pro", tools=["read", "edit", "test"],
        prompt={"brief": brief, "security": safe_dump(sec_res), "perf": safe_dump(perf_res)},
        max_steps=15, max_depth=0, token_budget=budget_tokens // 2, timeout_s=90, trace_id=task_id,
    )
```

## Casos Reais e Cenários de Produção

### Cenário 1: Explosão de Custo (14x) por Ping-Pong entre Revisão e Execução
- **Sintoma:** Um fluxo `Executor ↔ Reviewer` consumiu US$ 480 em uma única madrugada para corrigir 12 PRs, com latência média de 11 minutos por tarefa.
- **Causa Raiz:** Ausência de `max_steps` no ciclo de revisão e envio do diff completo + histórico inteiro de mensagens a cada turno. O Reviewer exigia microajustes estilísticos infinitos que o Executor desfazia no turno seguinte.
- **Resolução Exata:** Limitado o ciclo a `max_review_rounds = 2` com saída obrigatória em JSON (`{"approved": bool, "blocking_issues": [...]}`), separando bloqueantes de sugestões. O histórico foi substituído por um resumo de estado + diff incremental, reduzindo o custo por PR em **87%** e eliminando loops.

### Cenário 2: Race Condition em Workspace Compartilhado Durante Fan-Out
- **Sintoma:** 4 subagentes executores rodando em paralelo sobre o mesmo repositório sobrescreveram edições uns dos outros e quebraram `git status` com conflitos silenciosos.
- **Causa Raiz:** Subagentes com permissão de escrita compartilhavam o mesmo diretório de trabalho (`inherit`) sem particionamento de arquivos nem isolamento de branch.
- **Resolução Exata:** Alterada a topologia para que apenas subagentes *read-only* compartilhem o workspace; executores paralelos passaram a rodar em `git worktree` / branches isoladas por módulo, com uma etapa determinística de *merge + test suite* no nó *fan-in*.

## Edge Cases e Armadilhas Críticas

1. **Telefone Sem Fio (Lossy Handoff):** Resumir agressivamente a saída de um subagente pode descartar números exatos, IDs, stack traces ou flags críticas. *Como tratar:* exigir que o handoff separe `summary` (curto) de `verbatim_evidence` (IDs, trechos exatos, caminhos de arquivo).
2. **Deadlock de Dependência Circular entre Agentes:** Agente A aguarda validação de B enquanto B delega subverificação de volta para A. *Como tratar:* impor topologia estritamente acíclica (DAG) e manter um conjunto `visited_roles` no contexto de chamada.
3. **Thundering Herd de Rate Limit (HTTP 429) no Fan-Out:** Disparar 20 subagentes simultâneos estoura TPM/RPM da API e gera retries sincronizados. *Como tratar:* usar semáforo de concorrência (`asyncio.Semaphore(5)`) e *jitter* aleatório no backoff exponencial.
4. **Falha Silenciosa em `asyncio.gather`:** Um subagente retorna string de erro ou JSON truncado e o orquestrador interpreta como resultado válido. *Como tratar:* validar todo retorno contra schema estrito e propagar status explícito (`ok | partial | failed | timed_out`).
5. **Contaminação de Contexto por Prompt Injection Indireto:** Um subagente pesquisador lê um documento externo malicioso e repassa instruções injetadas ao executor privilegiado. *Como tratar:* delimitar dados não confiáveis em campos estruturados escapados e nunca concatenar saída bruta de pesquisa como instrução de sistema do executor.
6. **Orçamento de Tokens Fragmentado sem Reserva para Síntese:** Subagentes filhos consomem 100% do budget e o orquestrador falha na etapa final de agregação. *Como tratar:* reservar explicitamente 25–30% do `token_budget` para o nó *fan-in* antes de distribuir cotas aos filhos.

## Métricas de Sucesso
- Redução de latência via paralelismo >= `40%` em tarefas multi-arquivo
- 0 loops infinitos ou estouros de orçamento de tokens em produção

## Referências
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [AI-Brain-Framework — DAG Workflows](../../docs/dag_workflows.md)
