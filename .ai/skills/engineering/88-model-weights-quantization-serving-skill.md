# Model Weights, Quantization & Serving Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Gerenciar **pesos de modelos**, escolher formatos seguros (**safetensors**, **GGUF**), aplicar **quantização** (`BF16`, `FP8`, `INT8`, `AWQ`, `GPTQ`, `Q4_K_M`) equilibrando qualidade e memória, dimensionar **VRAM + KV-Cache** e operar engines de serving em produção (**vLLM**, **TGI**, **Ollama**, **llama.cpp**).

## Inputs
- Tamanho do modelo (ex.: 7B, 14B, 32B, 70B), janela de contexto alvo, concorrência e hardware disponível (GPU/CPU)

## Outputs
- Dimensionamento de VRAM (pesos + KV-cache + overhead)
- Escolha de formato/quantização e configuração de serving otimizada para **TTFT** e **TPOT**

## Guia de Quantização & Memória

| Precisão / Método | Bytes/Parâmetro | Uso Típico | Qualidade Relativa |
| :--- | :--- | :--- | :--- |
| **FP16 / BF16** | ~2.0 B | Baseline de treino e produção com GPU farta | 100% (referência) |
| **FP8 (H100/L40S)** | ~1.0 B | Produção high-throughput em GPUs modernas | ~99.5% |
| **AWQ / GPTQ (INT4)** | ~0.55 B | Serving em GPU com `vLLM` / `TGI` | ~97–99% |
| **GGUF `Q4_K_M` / `Q5_K_M`** | ~0.55–0.7 B | Execução local / híbrida CPU+GPU (`llama.cpp` / `Ollama`) | ~96–98% |

*Regra rápida de VRAM:* `VRAM_minima ≈ (Bilhões_de_parâmetros × bytes_por_param) × 1.2` (+ memória de **KV-Cache**, que cresce linearmente com `batch_size × context_length`).

## Invariantes
- **Preferir `safetensors` a `.bin`/`.pt`:** Arquivos pickle (`.bin`/`.pt`) permitem execução arbitrária de código ao carregar pesos; usar sempre `safetensors` ou `GGUF` verificado por SHA-256.
- **Avaliar Pós-Quantização:** Toda quantização (especialmente 4-bit) deve ser validada na suíte de avaliação (`43-model-evaluation-skill.md`) antes de ir a produção.
- **Continuous Batching & PagedAttention:** Em produção multi-usuário, usar engines com PagedAttention (`vLLM` / `TGI`) para evitar fragmentação de KV-Cache.

## Interfaces
- `43-model-evaluation-skill.md` & `87-finetuning-lora-dpo-skill.md` & `62-supply-chain-sbom-skill.md`

## Quando Usar
- Ao hospedar modelos open-weights (Llama, Qwen, DeepSeek, Gemma, Mistral) localmente ou em nuvem GPU

## Quando NÃO Usar
- Quando o projeto consome exclusivamente APIs gerenciadas sem hospedagem própria de pesos

## Anti-Patterns
- ❌ Carregar arquivos `.bin`/`.pt` de fontes desconhecidas com `torch.load(..., weights_only=False)`
- ❌ Esquecer de dimensionar o KV-Cache para janelas longas (32k–128k tokens) e sofrer OOM sob carga
- ❌ Quantizar para 2-bit/3-bit em tarefas de código/raciocínio sem medir degradação

## Exemplos

### Exemplo 1: Serving Seguro com vLLM (PagedAttention + Limite de Contexto)
```bash
vllm serve Qwen/Qwen2.5-Coder-14B-Instruct-AWQ \
  --quantization awq \
  --max-model-len 16384 \
  --gpu-memory-utilization 0.90 \
  --enable-prefix-caching
```

## Métricas de Sucesso
- **TTFT** (*Time to First Token*) < `500ms` e **TPOT** (*Time per Output Token*) < `40ms`
- 0 erros de OOM em pico de concorrência; 100% dos pesos verificados em `safetensors`/`GGUF`

## Referências
- [vLLM — PagedAttention & High-Throughput Serving](https://docs.vllm.ai/)
- [Hugging Face — Safetensors Security & Format](https://huggingface.co/docs/safetensors/)
