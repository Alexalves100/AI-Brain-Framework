# Model Weights, Quantization & Serving Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Segurança e Integridade de Pesos
- [ ] Carregar exclusivamente arquivos em formato `safetensors` ou `GGUF`; bloquear `.bin`/`.pt` (pickle) em pipelines de CI/CD e produção.
- [ ] Verificar checksum `SHA-256` e pinar *revision/commit hash* exato do repositório Hugging Face (nunca usar `main` flutuante em produção).
- [ ] Revisar licença do modelo (Apache-2.0, MIT, Llama Community License, etc.) e restrições comerciais antes do deploy.

### Quantização e Qualidade
- [ ] Selecionar o método de quantização compatível com o hardware real (ex.: `FP8` em H100/L40S; `AWQ` em A10G/L4/RTX 4090; `GGUF Q4_K_M/Q5_K_M` em CPU/Apple Silicon).
- [ ] Executar a suíte de avaliação de domínio (`43-model-evaluation-skill.md`) comparando `BF16` vs modelo quantizado (código, JSON estruturado, raciocínio longo) antes de promover.
- [ ] Validar se a calibração do quantizador (AWQ/GPTQ) usou amostras representativas do idioma e domínio alvo (não apenas inglês genérico).

### Dimensionamento de VRAM e Serving
- [ ] Calcular explicitamente `VRAM_total = Pesos + KV_Cache(max_num_seqs × max_model_len) + CUDA_Graphs/Overhead (~15%)` com margem de segurança.
- [ ] Habilitar *Continuous Batching*, *PagedAttention* e *Prefix Caching* (`--enable-prefix-caching`) quando houver system prompts longos repetidos.
- [ ] Configurar `--max-model-len` realista para o caso de uso (não deixar 128k aberto se o produto só usa 16k, evitando desperdício massivo de KV-Cache).
- [ ] Configurar *tensor parallelism* (`--tensor-parallel-size`) apenas quando o modelo não couber em 1 GPU, priorizando réplicas independentes para maior throughput.

### Observabilidade e SLA
- [ ] Exportar métricas Prometheus do engine (`/metrics`): `TTFT` (p50/p95/p99), `TPOT`, `kv_cache_usage_perc`, `num_requests_waiting` e taxa de *preemption*.
- [ ] Executar teste de carga com distribuição realista de tamanhos de prompt/saída antes de liberar tráfego de produção.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Pickle Inseguro, Sem Limite de Contexto e Sem Proteção de Memória)
```bash
# Carrega .bin inseguro da branch main flutuante, sem limite de contexto nem prefix caching
python -c "import torch; m = torch.load('model.bin')"
vllm serve Qwen/Qwen2.5-14B-Instruct \
  --gpu-memory-utilization 0.99
# Resultado sob carga: OOM imediato com prompts longos e fila infinita de requisições
```

### ✅ Sênior (Safetensors Pinado, AWQ/FP8, Prefix Caching e Limites Explícitos)
```bash
vllm serve Qwen/Qwen2.5-Coder-14B-Instruct-AWQ \
  --revision 8f3a9c2d1e4b5a6f7c8d9e0a1b2c3d4e5f6a7b8c \
  --load-format safetensors \
  --quantization awq_marlin \
  --dtype float16 \
  --max-model-len 16384 \
  --max-num-seqs 64 \
  --gpu-memory-utilization 0.88 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --disable-log-requests
```

## Casos Reais e Cenários de Produção

### Cenário 1: OOM Intermitente em Horário de Pico Mesmo com GPU "Sobrando" no Startup
- **Sintoma:** Servidor vLLM com Llama-3.1-8B-Instruct em GPU L4 (24 GB) iniciava normalmente com 16 GB ocupados, mas reiniciava com `CUDA Out of Memory` sempre que chegavam 10 requisições simultâneas com documentos de 20k tokens.
- **Causa Raiz:** `--max-model-len` estava no default de 131.072 tokens e `--gpu-memory-utilization` em `0.98`, deixando zero folga para picos de ativação de *prefill* e causando *preemption* em cascata no KV-Cache.
- **Resolução Exata:** Limitado `--max-model-len 16384`, reduzido `--gpu-memory-utilization 0.88`, habilitado `--enable-chunked-prefill` e `--kv-cache-dtype fp8`. O consumo estabilizou em 82% de VRAM com 0 OOMs e p95 de TTFT caiu de 2.4s para 380ms.

### Cenário 2: Queda Brusca de Precisão em Extração de Código Após Quantização 4-bit
- **Sintoma:** Após migrar um modelo 32B de `BF16` para `GPTQ-INT4` genérico, a taxa de código compilável caiu de 91% para 76%, especialmente em sintaxe com colchetes aninhados e português técnico.
- **Causa Raiz:** O checkpoint GPTQ foi calibrado apenas com 128 amostras curtas de texto em inglês (WikiText), degradando canais críticos (*salient weights*) responsáveis por sintaxe de código.
- **Resolução Exata:** Substituído por quantização `AWQ` (que protege os 1% de pesos mais salientes) com kernel `awq_marlin` e validado na suíte interna de código/português. A taxa de compilação retornou para 89.8% com ganho de 2.3x em throughput.

## Edge Cases e Armadilhas Críticas

1. **Fragmentação de KV-Cache por Prompts Longos Misturados com Curtos:** Um único prompt de 64k tokens pode bloquear o *prefill* de dezenas de requisições curtas (*head-of-line blocking*). *Como tratar:* habilitar `--enable-chunked-prefill` e separar pools de serving para tráfego interativo vs batch longo.
2. **Incompatibilidade de Kernel Hardware × Quantização:** Rodar `FP8` em GPUs pré-Ada/Hopper (ex.: A100/T4) cai em emulação lenta em software, ficando pior que `FP16`. *Como tratar:* verificar compute capability da GPU (`>= 8.9` para FP8 nativo; `>= 8.0` para BF16/Marlin).
3. **Prefix Caching Ineficaz por Timestamp Dinâmico no System Prompt:** Colocar `Data atual: 2026-07-28 14:32:01` na primeira linha do system prompt invalida 100% do cache de prefixo a cada segundo. *Como tratar:* manter o prefixo estático no topo e mover dados dinâmicos para o final do prompt do usuário.
4. **Degradação Silenciosa com `kv-cache-dtype fp8` sem Calibração:** Em alguns modelos de raciocínio longo, quantizar o KV-Cache sem *scaling factors* calibrados aumenta alucinação em contextos > 16k. *Como tratar:* rodar benchmark *Needle-in-a-Haystack* antes de ativar KV-Cache em FP8.
5. **Cold Start de 3–5 Minutos no Autoscaling Kubernetes:** Baixar 40 GB de pesos do Hugging Face a cada novo pod mata o SLA durante picos. *Como tratar:* pré-aquecer pesos em volume local NVMe/PVC ou imagem oci/bucket regional com download paralelo (`hf_transfer`).
6. **Tensor Parallelism Sem NVLink (PCIe Apenas):** Dividir um modelo 70B em 4 GPUs conectadas só via PCIe gera gargalo severo de `all-reduce` a cada camada, piorando o TPOT. *Como tratar:* preferir quantização para caber em menos GPUs ou usar instâncias com NVLink.

## Métricas de Sucesso
- **TTFT** (*Time to First Token*) < `500ms` e **TPOT** (*Time per Output Token*) < `40ms`
- 0 erros de OOM em pico de concorrência; 100% dos pesos verificados em `safetensors`/`GGUF`

## Referências
- [vLLM — PagedAttention & High-Throughput Serving](https://docs.vllm.ai/)
- [Hugging Face — Safetensors Security & Format](https://huggingface.co/docs/safetensors/)
