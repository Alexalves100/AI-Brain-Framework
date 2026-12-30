# Generative Video Agent Pipeline Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar pipelines confiáveis, auditáveis e economicamente previsíveis para **agentes de geração e edição de vídeo**, dividindo o fluxo em etapas determinísticas (roteiro → storyboard → geração por cenas → controle de qualidade visual/áudio → pós-produção `ffmpeg` → marca d'água/proveniência **C2PA**), com controle estrito de custo GPU/API, consistência de personagens e compliance de direitos autorais.

## Inputs
- Briefing criativo, público-alvo, duração máxima, proporção (`16:9`, `9:16`, `1:1`), assets de referência (marca, produto, voz)
- Orçamento máximo por vídeo (USD / GPU-segundos) e política de moderação/direitos autorais

## Outputs
- Vídeo final renderizado (`MP4/H.264` ou `AV1`) com áudio normalizado (`-14 LUFS`), legendas sincronizadas (`.srt`/`.vtt`) e metadados **C2PA**
- Relatório de custo real, seeds/versões de modelo usadas e aprovação de qualidade (QA)

## Pipeline em 6 Estágios Confiáveis

| Estágio | Responsável | Controle de Qualidade |
| :--- | :--- | :--- |
| **1. Roteiro & Shot List** | Agente Roteirista (JSON) | Duração exata por cena (4–8s), narração sincronizada com tempo real (~140 palavras/min) |
| **2. Storyboard / Keyframes** | Modelo de Imagem (ex.: Nano Banana / Flux) | Valida composição, identidade visual e consistência de personagem **antes** de gastar com vídeo |
| **3. Geração de Clipes** | Modelo de Vídeo (Veo / Gemini Omni / Wan / CogVideoX) | Geração paralela por cena com `seed` registrada, limite de retries e teto de custo |
| **4. Áudio & Narração** | TTS Neural + Trilha licenciada | Normalização loudness (`-14 LUFS`), sincronização labial/temporal, sem música com copyright |
| **5. QA Automatizado** | VLM Critic + `ffmpeg` probe | Checa artefatos graves (texto distorcido, flicker, cortes abruptos, duração, resolução, áudio mudo) |
| **6. Montagem & Proveniência** | `ffmpeg` + **C2PA** + HITL | Transições limpas, legendas, metadados de origem sintética e aprovação humana antes de publicar |

## Invariantes
- **Storyboard Antes do Vídeo:** Nunca gerar vídeo direto de um briefing vago sem aprovar roteiro e keyframes (evita desperdício de 5–10x em GPU/API).
- **Orçamento Máximo por Job (`max_cost_usd`):** Todo pipeline de vídeo deve abortar ou pausar para aprovação antes de ultrapassar o teto de custo/retries.
- **Compliance de Direitos Autorais e Imagem:** Proibido gerar semelhança de pessoas reais sem consentimento formal, marcas registradas de terceiros ou trilhas sem licença comercial.
- **Proveniência Transparente:** Embutir metadados **C2PA** / watermark indicando conteúdo gerado ou editado por IA quando aplicável.

## Interfaces
- `86-multi-agent-subagents-orchestration-skill.md` & `88-model-weights-quantization-serving-skill.md` & `67-llm-agent-security-skill.md`

## Quando Usar
- Em vídeos de treinamento corporativo, demonstrações de produto, marketing em escala, social media (`9:16`) e localização multilíngue

## Quando NÃO Usar
- Em transmissões ao vivo de baixíssima latência ou conteúdos regulados que proíbem mídia sintética

## Anti-Patterns
- ❌ Pedir um vídeo inteiro de 60 segundos em um único prompt (gera perda severa de coerência temporal)
- ❌ Deixar o agente regenerar cenas em loop infinito até "ficar bom" (estoura fatura de GPU/API)
- ❌ Publicar vídeo automaticamente em redes sociais sem revisão humana final (HITL)

## Checklist Completo de Implementação e Auditoria
- [ ] Roteiro estruturado em JSON com `scene_id`, `duration_sec`, `visual_prompt`, `narration_text` e `camera_motion`.
- [ ] Validação de ritmo: texto da narração compatível com a duração da cena (evita áudio atropelado).
- [ ] Geração e aprovação de keyframes/imagens de referência antes da síntese de vídeo.
- [ ] Limite rígido de retries por cena (máximo `2` regenerações automáticas) e `max_cost_usd` por job.
- [ ] Registro de reprodutibilidade: `model_version`, `seed`, `prompt` e `asset_hashes` salvos no manifesto do job.
- [ ] Validação técnica pós-render com `ffprobe` (codec, FPS, resolução, duração, presença de faixa de áudio sem clipping).
- [ ] Checagem de moderação de conteúdo (NSFW, violência, deepfake não autorizado) na entrada e na saída.
- [ ] Normalização de áudio (`-14 LUFS`) e geração automática de legendas acessíveis (`.srt`/`.vtt`).
- [ ] Assinatura de proveniência **C2PA** ou watermark configurado conforme política da organização.
- [ ] Gate de aprovação humana (HITL) obrigatório antes de publicação externa.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Antes (Frágil — prompt único, sem controle de custo ou QA)
```python
def generate_video_bad(video_api, topic: str):
    return video_api.generate(f"Crie um vídeo de 60 segundos sobre {topic}")
```

### ✅ Depois (Sênior — pipeline por cenas com teto de custo e validação `ffprobe`)
```python
from dataclasses import dataclass
from typing import List

@dataclass(frozen=True)
class SceneSpec:
    scene_id: str
    duration_sec: int
    visual_prompt: str
    max_retries: int = 2

def run_video_budget_guard(scenes: List[SceneSpec], cost_per_sec: float, max_budget_usd: float) -> float:
    estimated = sum(s.duration_sec * cost_per_sec for s in scenes)
    if estimated > max_budget_usd:
        raise ValueError(f"Estimated cost ${estimated:.2f} exceeds budget ${max_budget_usd:.2f}")
    return estimated
```

## Casos Reais e Cenários de Produção
- **Caso 1 — Texto ilegível renderizado dentro do vídeo:** Modelos de vídeo frequentemente distorcem palavras em placas/telas. **Solução:** gerar vídeo limpo sem texto na cena e aplicar tipografia/títulos vetoriais nítidos na camada de pós-produção via `ffmpeg`/Remotion.
- **Caso 2 — Explosão de custo por loop de regeneração:** Um agente avaliador rejeitava a mesma cena 15 vezes seguidas tentando corrigir um detalhe impossível. **Solução:** limitar `max_retries = 2` por cena e escalar para escolha humana entre os melhores takes gerados.

## Edge Cases e Armadilhas Críticas
- **Inconsistência de personagem entre cenas:** Fixar imagem de referência (*character sheet* / *first-frame conditioning*) em todas as cenas do mesmo personagem.
- **Dessincronização de áudio e vídeo (A/V drift):** Sempre medir a duração real do áudio TTS primeiro e ajustar a duração do clipe de vídeo para casar com o áudio.
- **Proporções mistas (`16:9` vs `9:16`):** Definir *safe zones* de enquadramento para não cortar rostos ou legendas em Reels/Shorts/TikTok.
- **Alucinação de mãos/logos:** Para logos de marca, sobrepor o PNG/SVG oficial na pós-produção em vez de pedir ao modelo para desenhar o logo.
- **Jobs longos e falhas de rede:** Tornar cada cena um nó idempotente em fila/DAG com checkpoint em storage (se a cena 5 falhar, não regerar as cenas 1–4).

## Métricas de Sucesso
- Custo por minuto de vídeo finalizado dentro do orçamento previsto (`<= max_budget_usd`)
- Taxa de aprovação na primeira revisão humana >= `80%` e 0 violações de copyright/moderação

## Referências
- [C2PA — Coalition for Content Provenance and Authenticity](https://c2pa.org/)
- [FFmpeg Documentation — Audio Loudness & Video Filters](https://ffmpeg.org/documentation.html)
