# Fine-Tuning, LoRA, QLoRA & Alignment (DPO) Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Decisão e Baseline
- [ ] Medir e registrar baseline completo de Prompt Engineering + Few-Shot + RAG no conjunto de teste *hold-out* antes de aprovar qualquer treino.
- [ ] Confirmar que o problema é de comportamento/formato/domínio/latência e não de conhecimento mutável (que pertence a RAG/PageIndex).
- [ ] Definir critério objetivo de *Go/No-Go* (ex.: ganho >= +8% em F1/Exact Match ou redução >= 50% de latência/custo vs baseline).

### Curadoria e Governança de Dataset
- [ ] Remover PII, segredos, tokens e dados sem base legal/licença antes de persistir o dataset de treino.
- [ ] Executar deduplicação exata e *near-deduplication* (MinHash / embeddings) para evitar memorização de exemplos repetidos.
- [ ] Realizar split `train / val / test` agrupado por entidade, usuário ou documento (`GroupKFold`) para garantir zero *data leakage*.
- [ ] Validar 100% das linhas contra o *chat template* exato do modelo base (tokens especiais `<|im_start|>`, `<|eot_id|>`, máscara de loss apenas na resposta do `assistant`).

### Treinamento (SFT / LoRA / QLoRA / DPO)
- [ ] Configurar `r` (8–64), `lora_alpha` (`2 * r`), `target_modules` (atenção + MLP), `learning_rate` conservador (`1e-4` a `2e-4` para LoRA; `5e-6` para DPO) e *cosine scheduler* com *warmup*.
- [ ] Monitorar `eval_loss` por época/step com *early stopping* para interromper antes de *overfitting* (geralmente 1–3 épocas em SFT).
- [ ] No DPO, garantir que o modelo de referência (`ref_model`) seja exatamente o checkpoint pós-SFT e calibrar `beta` (`0.1–0.3`).

### Avaliação Pós-Treino e Promoção
- [ ] Executar suíte de regressão geral (raciocínio, segurança, seguimento de instruções) para detectar *catastrophic forgetting*.
- [ ] Testar o adaptador mesclado (`merge_and_unload`) vs não mesclado e registrar hash SHA-256 + hiperparâmetros + versão do dataset no registro de modelos.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Treino Cego, Vazamento de Dados e Overfitting)
```python
# Sem baseline, split aleatório por linha (vaza documentos entre train e val),
# treina só q_proj por 10 épocas e calcula loss no prompt do usuário também.
trainer = SFTTrainer(
    model="meta-llama/Llama-3.1-8B-Instruct",
    train_dataset=raw_df.sample(frac=0.9),
    eval_dataset=raw_df.sample(frac=0.1),
    peft_config=LoraConfig(r=8, lora_alpha=8, target_modules=["q_proj"]),
    args=TrainingArguments(num_train_epochs=10, learning_rate=5e-4, fp16=True),
)
```

### ✅ Sênior (QLoRA Estável, Split por Entidade, Loss Apenas no Assistant e Eval Contínuo)
```python
from peft import LoraConfig
from trl import SFTTrainer, SFTConfig

peft_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
)

sft_config = SFTConfig(
    output_dir="artifacts/sft-v2",
    num_train_epochs=2,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=8,
    learning_rate=1.5e-4,
    lr_scheduler_type="cosine",
    warmup_ratio=0.05,
    bf16=True,
    assistant_only_loss=True,          # Loss calculada apenas nos tokens de resposta
    eval_strategy="steps",
    eval_steps=100,
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    max_length=4096,
    seed=42,
)
# train_ds e val_ds previamente separados por doc_id/tenant_id e higienizados de PII
trainer = SFTTrainer(model=base_model, train_dataset=train_ds, eval_dataset=val_ds, peft_config=peft_config, args=sft_config)
```

## Casos Reais e Cenários de Produção

### Cenário 1: Modelo Pós-SFT Gera JSON Perfeito mas Esquece Como Recusar Pedidos Inseguros
- **Sintoma:** Após fine-tuning LoRA em 8.000 exemplos de extração JSON, o modelo atingiu 99.2% de schema válido, mas passou a responder solicitações fora de escopo e perdeu guardrails básicos de recusa.
- **Causa Raiz:** *Catastrophic forgetting* causado por dataset 100% homogêneo (zero exemplos de recusa ou instrução geral) combinado com 5 épocas e `learning_rate=3e-4`.
- **Resolução Exata:** Adicionado 10% de *replay data* (exemplos de instrução geral e recusas seguras no mesmo formato), reduzido treino para 2 épocas com `lr=1e-4` e aplicado DPO leve (600 pares *chosen/rejected* de recusa). Schema manteve 98.9% e regressão geral caiu para < 1%.

### Cenário 2: Divergência Silenciosa entre Treino e Produção por Chat Template Incorreto
- **Sintoma:** O modelo atingiu `eval_loss = 0.21` no treino, mas em produção via vLLM entrava em loop infinito repetindo a última frase até estourar `max_tokens`.
- **Causa Raiz:** O dataset de treino usava um template manual sem o token de parada exato (`<|eot_id|>`) do tokenizer oficial, fazendo com que o modelo nunca aprendesse a emitir o EOS correto durante o serving.
- **Resolução Exata:** Padronizada a formatação usando `tokenizer.apply_chat_template(messages, tokenize=False)` tanto no pré-processamento quanto na inferência, e adicionado teste automatizado verificando presença do `eos_token_id` em 100% das amostras.

## Edge Cases e Armadilhas Críticas

1. **Calcular Loss nos Tokens do Prompt/System:** Sem `assistant_only_loss=True` (ou masking com `-100`), o modelo desperdiça capacidade memorizando instruções de sistema repetitivas. *Como tratar:* mascarar explicitamente tudo que precede a resposta do assistente.
2. **DPO com Pares *Chosen/Rejected* Muito Parecidos ou Fora de Distribuição:** Se `chosen` vem de um modelo muito diferente do SFT base, o DPO degrada a fluência e colapsa a probabilidade de ambos os pares. *Como tratar:* gerar candidatos *on-policy* a partir do próprio checkpoint SFT e filtrar pares com margem clara de qualidade.
3. **Treinar em `fp16` com Modelos BF16 Nativos (Llama 3 / Qwen 2.5):** Causa *overflow* de gradientes (`NaN` loss) rapidamente. *Como tratar:* usar sempre `bf16=True` em GPUs Ampere/Hopper+ ou `fp32` em hardware legado.
4. **Esquecer de Mesclar ou Versionar o Tokenizer Modificado:** Adicionar tokens especiais (ex.: `<|tool_call|>`) sem salvar o tokenizer junto ao adaptador quebra o carregamento em produção. *Como tratar:* salvar `tokenizer.save_pretrained()` junto a cada checkpoint e travar versões em manifesto.
5. **Degradação ao Fazer Merge de LoRA em Pesos Quantizados (QLoRA):** Somar adaptador `bf16` diretamente sobre pesos `NF4` introduz erro de arredondamento severo. *Como tratar:* recarregar o modelo base em `bf16/fp16`, aplicar `merge_and_unload()` e só depois re-quantizar para AWQ/FP8/GGUF.
6. **Contaminação de Benchmark no Dataset Sintético:** Usar LLM frontier para gerar dados sintéticos que acidentalmente replicam perguntas do conjunto de teste infla artificialmente as métricas. *Como tratar:* rodar checagem de n-gram overlap (13-gram) entre `train` e `test` antes do treino.

## Métricas de Sucesso
- Ganho mensurável sobre o baseline (Prompt+RAG) no conjunto de teste hold-out
- Queda < `2%` em benchmarks de regressão geral (sem *catastrophic forgetting*)

## Referências
- [Hu et al. — LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685)
- [Rafailov et al. — Direct Preference Optimization (DPO)](https://arxiv.org/abs/2305.18290)
