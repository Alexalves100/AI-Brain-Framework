# Multi-Agent & Subagents Orchestration Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Métricas de Sucesso
- Redução de latência via paralelismo >= `40%` em tarefas multi-arquivo
- 0 loops infinitos ou estouros de orçamento de tokens em produção

## Referências
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [AI-Brain-Framework — DAG Workflows](../../docs/dag_workflows.md)
