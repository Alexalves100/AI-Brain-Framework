# RAG & PageIndex (Hierarchical Tree Retrieval) Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar arquiteturas de recuperação de conhecimento (**RAG Híbrido** e **PageIndex — recuperação hierárquica baseada em raciocínio sem vetores**) com regras rígidas de chunking, filtragem multi-tenant, reranking, citações verificáveis e avaliação contínua (**Recall@K**, **Faithfulness**, **Groundedness**).

## Inputs
- Corpus documental (PDFs longos, contratos, manuais técnicos, wikis, código, tickets)
- Requisitos de precisão, latência, isolamento multi-tenant (ACLs) e rastreabilidade por página/seção

## Outputs
- Pipeline de indexação e recuperação (Hybrid RAG e/ou **PageIndex Tree**)
- Regras de citação obrigatória (`source_file`, `page`/`section`) e política de abstinência (*"não encontrado na fonte"*)

## RAG Tradicional (Vetorial/Híbrido) vs PageIndex (Tree-Based Reasoning)

| Critério | Hybrid RAG (BM25 + Embeddings + Rerank) | **PageIndex** (Índice Hierárquico de Árvore) |
| :--- | :--- | :--- |
| **Como funciona** | Quebra docs em chunks → busca vetorial + lexical → rerank | Gera uma **árvore hierárquica (sumário estruturado com resumos + páginas)** e o LLM navega por raciocínio até as páginas exatas |
| **Melhor para** | Milhares de docs curtos, FAQs, tickets, busca semântica ampla | **PDFs longos e densos** (contratos, balanços financeiros, normas técnicas, manuais) onde referências cruzadas ("conforme §4.2") importam |
| **Chunking** | Sensível ao tamanho/overlap do chunk | **Sem chunking arbitrário** — preserva estrutura natural de capítulos, seções e páginas |
| **Vantagem-chave** | Baixa latência em escala massiva | Alta precisão em perguntas multi-hop e rastreabilidade exata por página/seção |

## Regras Obrigatórias de RAG & PageIndex
1. **Busca Híbrida + Reranking (no RAG):** Nunca depender apenas de similaridade cosseno pura; combinar **BM25 (lexical)** + **Vector (semântico)** via **RRF (Reciprocal Rank Fusion)** + **Cross-Encoder Reranker**.
2. **Chunking Semântico (no RAG):** Quebrar por estrutura (headings, parágrafos, funções AST) — nunca cortar tabelas ou blocos de código no meio; manter metadados (`doc_id`, `tenant_id`, `section`, `page`).
3. **Estrutura PageIndex (em docs longos):** Construir árvore JSON `{title, start_page, end_page, summary, children[]}`; o agente primeiro lê o índice da árvore, seleciona os nós relevantes e só então carrega as páginas exatas.
4. **Isolamento Multi-Tenant Antes do Ranking:** Filtrar por `tenant_id` e ACLs **antes** da recuperação (pre-filtering) — nunca pós-filtrar resultados já recuperados.
5. **Grounding & Citação Estrita:** Toda afirmação factual gerada deve citar documento + página/seção; se a evidência não estiver no contexto recuperado, responder explicitamente que não há evidência suficiente.

## Invariantes
- **Zero Vazamento Cross-Tenant:** Toda query RAG/PageIndex exige `tenant_id` obrigatório no filtro.
- **Zero Alucinação Silenciosa:** Respostas sem evidência recuperada devem se abster em vez de inventar.
- **Deduplicação e Versionamento:** Atualizar/remover documento na origem deve atualizar/remover imediatamente seus nós no índice (evita citar versões revogadas).

## Interfaces
- `76-nosql-redis-vector-db-skill.md` — `pgvector` / HNSW
- `67-llm-agent-security-skill.md` — Proteção contra RAG poisoning e indirect prompt injection
- `43-model-evaluation-skill.md` — Métricas de avaliação (RAGAS / Recall@K / Faithfulness)

## Quando Usar
- Sempre que um agente/LLM precisar responder com base em documentos privados, normas, contratos ou bases de conhecimento atualizáveis

## Quando NÃO Usar
- Quando o problema é puramente de estilo/formatação sem consulta a documentos externos

## Anti-Patterns
- ❌ Quebrar PDFs em chunks cegos de 500 caracteres cortando tabelas e cláusulas ao meio
- ❌ Usar busca vetorial pura para códigos de erro, SKUs ou nomes exatos (onde BM25/PageIndex brilha)
- ❌ Injetar 50 chunks irrelevantes no prompt (*Lost in the Middle* degrada a resposta)

## Exemplos

### Exemplo 1: Estrutura de Nó PageIndex (Árvore Hierárquica de Documento)
```json
{
  "doc_id": "contrato_saas_2026.pdf",
  "tenant_id": "tenant_abc",
  "tree": [
    {
      "node_id": "sec_4",
      "title": "4. SLA e Penalidades",
      "start_page": 12,
      "end_page": 15,
      "summary": "Define disponibilidade mínima de 99.9%, janela de manutenção e créditos por indisponibilidade.",
      "children": [
        {"node_id": "sec_4_2", "title": "4.2 Cálculo de Créditos", "start_page": 14, "end_page": 15, "summary": "Tabela de descontos progressivos em fatura."}
      ]
    }
  ]
}
```

## Métricas de Sucesso
- **Recall@5 >= 90%** e **Faithfulness / Groundedness >= 95%**
- 100% das respostas com citação rastreável (`doc_id` + página/seção) e 0 vazamentos cross-tenant

## Referências
- [PageIndex — Vectorless, Reasoning-Based RAG](https://github.com/VectifyAI/PageIndex)
- [RAGAS — Retrieval Augmented Generation Assessment](https://docs.ragas.io/)
