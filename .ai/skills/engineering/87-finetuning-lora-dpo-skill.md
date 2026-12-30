# Fine-Tuning, LoRA, QLoRA & Alignment (DPO) Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Decidir com rigor técnico entre **Prompt Engineering**, **RAG** e **Fine-Tuning**, e conduzir pipelines de adaptação de pesos (**SFT**, **LoRA / QLoRA**, **DPO / RLHF**) com curadoria de datasets, prevenção de *overfitting* e *catastrophic forgetting*, e avaliação objetiva antes/depois.

## Inputs
- Problema alvo (estilo/formato, domínio especializado, latência/custo, conhecimento dinâmico)
- Dataset de treino/validação/teste (JSONL) e métricas de baseline (prompt + RAG)

## Outputs
- Decisão documentada (Prompt vs RAG vs Fine-Tuning)
- Pipeline reproduzível de SFT/LoRA/DPO com hiperparâmetros, splits sem vazamento e relatório de avaliação

## Matriz de Decisão: Prompt vs RAG vs Fine-Tuning

| Necessidade | Melhor Abordagem | Por quê? |
| :--- | :--- | :--- |
| Conhecimento atualizado frequentemente (docs, preços, tickets) | **RAG / PageIndex** | Pesos congelam no treino; RAG atualiza em segundos com citações |
| Estilo, tom, formato JSON rígido, jargão ou distilação de modelo menor | **Fine-Tuning (SFT / LoRA)** | Internaliza comportamento e reduz tamanho do prompt e latência |
| Preferências humanas (recusar respostas ruins, escolher melhor código) | **DPO / ORPO** | Mais simples e estável que PPO/RLHF clássico usando pares *(chosen, rejected)* |
| Prototipação rápida ou tarefa geral | **Prompt Engineering + Few-Shot** | Custo zero de treino e iteração imediata |

## Técnicas de Adaptação de Pesos
- **LoRA (Low-Rank Adaptation):** congela os pesos base e treina matrizes de baixo posto (`r=8..64`, `alpha=2*r`) nos módulos de atenção/MLP (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate/up/down_proj`).
- **QLoRA:** carrega o modelo base em **NF4 (4-bit)** + *double quantization* + adaptadores LoRA em `bf16`, reduzindo VRAM em ~70%.
- **DPO (Direct Preference Optimization):** alinha o modelo pós-SFT usando pares `(prompt, chosen, rejected)` sem precisar de modelo de recompensa separado.

## Invariantes
- **Baseline Antes do Treino:** Nunca iniciar fine-tuning sem antes medir um baseline sólido de Prompt + RAG no conjunto de validação.
- **Qualidade > Volume no Dataset:** 1.000 exemplos limpos, deduplicados e revisados superam 100.000 exemplos ruidosos; remover PII antes do treino.
- **Split Sem Data Leakage:** Separar `train / val / test` por entidade/documento para evitar contaminação.
- **Teste de Regressão Geral:** Avaliar não só a tarefa alvo, mas também capacidades gerais para detectar *catastrophic forgetting*.

## Interfaces
- `42-prompt-engineering-skill.md` & `43-model-evaluation-skill.md`
- `88-model-weights-quantization-serving-skill.md` & `89-rag-pageindex-retrieval-skill.md`

## Quando Usar
- Quando prompt + RAG atingiram teto de qualidade, latência ou custo de tokens em tarefas repetitivas de formato/domínio específico

## Quando NÃO Usar
- Para tentar "ensinar" fatos mutáveis (políticas, estoque, base de clientes) ao modelo — use RAG/PageIndex

## Anti-Patterns
- ❌ Fazer fine-tuning para injetar documentação que muda toda semana
- ❌ Treinar por 10+ épocas em dataset pequeno (memorização e colapso de generalização)
- ❌ Misturar exemplos com PII/segredos de clientes no dataset de treino

## Exemplos

### Exemplo 1: Formato JSONL Padrão para SFT (Chat) e DPO
```json
{"messages": [{"role": "system", "content": "Você é um auditor de segurança."}, {"role": "user", "content": "Avalie: eval(x)"}, {"role": "assistant", "content": "{\"cwe\": \"CWE-95\", \"severity\": \"high\"}"}]}
```
```json
{"prompt": "Como prevenir SQL Injection?", "chosen": "Use queries parametrizadas ($1/%s).", "rejected": "Use replace(\"'\", \"\") na string."}
```

## Métricas de Sucesso
- Ganho mensurável sobre o baseline (Prompt+RAG) no conjunto de teste hold-out
- Queda < `2%` em benchmarks de regressão geral (sem *catastrophic forgetting*)

## Referências
- [Hu et al. — LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685)
- [Rafailov et al. — Direct Preference Optimization (DPO)](https://arxiv.org/abs/2305.18290)
