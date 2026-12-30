# NoSQL, Redis & Vector Databases Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Arquitetar e operar bancos **NoSQL** (documentos/chave-valor), padrões avançados de **Redis** (Cache-Aside, Rate Limiting, Streams, Pub/Sub, Distributed Locks) e **Vector Databases** (**pgvector**, Qdrant, Pinecone) para busca semântica e **RAG multi-tenant** com alta performance e baixo custo.

## Inputs
- Padrões de acesso (leitura/escrita, TTL, consistência eventual vs forte)
- Dimensão de embeddings, volume de vetores e requisitos de filtragem por metadados/tenant

## Outputs
- Modelagem de chaves/documentos com política de TTL, evicção e invalidação
- Arquitetura de índice vetorial (**HNSW** / **IVFFlat**) com busca híbrida (BM25 + vetorial + RRF)

## Padrões Essenciais

| Tecnologia | Padrão Recomendado | Cuidados Críticos |
| :--- | :--- | :--- |
| **Redis Cache** | *Cache-Aside* com TTL + jitter aleatório | Prevenir *cache stampede* (singleflight/lock) e *cache penetration* (cachear misses curtos) |
| **Redis Queues** | *Redis Streams* (`XADD`/`XREADGROUP`) | Preferir Streams a Pub/Sub quando precisar de persistência, ACK e replay |
| **NoSQL Document** | Modelar pelo padrão de leitura (*embedding* vs *referencing*) | Evitar documentos ilimitados (> 16MB no MongoDB); indexar campos de filtro |
| **Vector DB (RAG)** | **HNSW** + busca híbrida (lexical + semântica) + Reciprocal Rank Fusion | Aplicar filtro de `tenant_id` / ACL **antes** (pre-filtering) para evitar vazamento e recall zero |

## Invariantes
- **Todo Cache Tem TTL:** Nenhuma chave de cache pode ser criada sem expiração (`EX`/`PX`), com *jitter* para evitar expiração sincronizada.
- **Namespace Explícito em Chaves:** Sempre prefixar chaves (`{env}:{tenant_id}:{domain}:{id}`) para isolar dados e facilitar auditoria.
- **Isolamento Multi-Tenant em Vector DB:** Toda consulta vetorial em ambiente multi-tenant DEVE filtrar por `tenant_id` antes de ranquear resultados.

## Interfaces
- `29-caching-skill.md` & `47-search-skill.md` & `67-llm-agent-security-skill.md`

## Quando Usar
- Ao projetar camadas de cache distribuído, filas leves, catálogos flexíveis ou pipelines RAG com embeddings

## Quando NÃO Usar
- Como banco primário transacional para dados financeiros/contábeis que exigem ACID relacional estrito

## Anti-Patterns
- ❌ Usar `KEYS *` em produção no Redis (bloqueia a thread única; usar `SCAN`)
- ❌ Armazenar embeddings de todos os tenants sem filtro de ACL no índice vetorial
- ❌ Usar cache sem estratégia clara de invalidação ou sem TTL

## Exemplos

### Exemplo 1: Busca Vetorial HNSW Multi-Tenant com `pgvector`
```sql
CREATE INDEX CONCURRENTLY idx_chunks_embedding_hnsw
    ON document_chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

SELECT id, content, 1 - (embedding <=> $2::vector) AS similarity
FROM document_chunks
WHERE tenant_id = $1
ORDER BY embedding <=> $2::vector
LIMIT 10;
```

## Métricas de Sucesso
- Cache hit ratio `>= 85%` em endpoints de leitura intensiva
- Recall@10 `>= 90%` em buscas vetoriais com latência `p95 < 100ms`

## Referências
- [pgvector — Open-source vector similarity search for Postgres](https://github.com/pgvector/pgvector)
- [Redis Best Practices & Memory Optimization](https://redis.io/docs/latest/)
