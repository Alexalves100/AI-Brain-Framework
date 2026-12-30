# NoSQL, Redis & Vector Databases Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Fase 1: Redis — Modelagem, TTL & Resiliência
- [ ] Padronizar namespace hierárquico em todas as chaves (`{env}:{tenant_id}:{domain}:{entity}:{id}`) para isolamento e auditoria de memória.
- [ ] Definir TTL explícito em 100% das chaves de cache + **jitter aleatório** (`±10–20%`) para evitar expiração sincronizada (*thundering herd*).
- [ ] Proteger chaves quentes (*hot keys*) contra **Cache Stampede** usando lock distribuído curto / *singleflight* ou *probabilistic early expiration*.
- [ ] Prevenir **Cache Penetration** (consultas repetidas a IDs inexistentes) cacheando sentinelas `NULL` com TTL curto (`30–60s`) ou usando Bloom Filter.
- [ ] Configurar política de evicção explícita (`maxmemory-policy allkeys-lru` ou `volatile-lfu` para cache; `noeviction` para instâncias que guardam filas/Streams/locks).

### Fase 2: NoSQL Documental & Modelagem de Acesso
- [ ] Modelar documentos a partir dos padrões reais de leitura (*access-pattern driven*): *embedding* para dados `1:few` lidos juntos e *referencing* para relações `1:many` ilimitadas.
- [ ] Garantir limites rígidos de crescimento em arrays embutidos (evitar *unbounded arrays* que estouram o limite de 16MB do MongoDB e degradam I/O).
- [ ] Criar índices compostos respeitando a regra ESR (Equality → Sort → Range) e monitorar *Collection Scans* (`COLLSCAN`).

### Fase 3: Vector Databases & RAG Multi-Tenant
- [ ] Aplicar **pre-filtering** obrigatório por `tenant_id` / ACL (ou particionamento/coleções por tenant em clientes enterprise) antes do ranqueamento vetorial.
- [ ] Configurar parâmetros do índice **HNSW** (`m`, `ef_construction`, `ef_search`) calibrados por benchmark de `Recall@10` vs latência `p95`.
- [ ] Combinar busca vetorial (densa) com busca lexical (**BM25 / `tsvector`**) usando **Reciprocal Rank Fusion (RRF)** para não perder códigos, SKUs, nomes próprios e siglas exatas.
- [ ] Versionar o modelo de embedding nos metadados (`embedding_model`, `embedding_dim`) para permitir reindexação zero-downtime ao trocar de modelo.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Stampede no Redis, `KEYS *` bloqueante e RAG sem filtro de tenant)
```python
# Redis sem TTL, sem jitter, vulnerável a stampede e usando KEYS * em produção
def get_user_profile(redis_client, db, user_id):
    raw = redis_client.get(f"user:{user_id}")
    if raw:
        return json.loads(raw)
    data = db.fetch_user(user_id)
    redis_client.set(f"user:{user_id}", json.dumps(data))  # Sem TTL -> vaza RAM!
    return data

def invalidate_all_users(redis_client):
    for key in redis_client.keys("user:*"):  # TRAVA o Redis inteiro!
        redis_client.delete(key)
```

### ✅ Sênior (Namespace, TTL + Jitter, Cache de Miss Curto e `SCAN` / Versioned Key)
```python
import json, random

NULL_SENTINEL = "__NULL__"

def get_user_profile(redis_client, db, tenant_id: str, user_id: str):
    key = f"prod:{tenant_id}:profile:v1:{user_id}"
    raw = redis_client.get(key)
    if raw is not None:
        return None if raw == NULL_SENTINEL else json.loads(raw)

    # Lock curto (singleflight) evita stampede em hot keys
    lock_key = f"lock:{key}"
    if redis_client.set(lock_key, "1", nx=True, ex=5):
        try:
            data = db.fetch_user(tenant_id, user_id)
            if data is None:
                redis_client.set(key, NULL_SENTINEL, ex=45)  # Anti-penetration
                return None
            ttl = 300 + random.randint(-30, 30)  # TTL com jitter ±10%
            redis_client.set(key, json.dumps(data), ex=ttl)
            return data
        finally:
            redis_client.delete(lock_key)

    # Fallback curto enquanto outro worker popula o cache
    return db.fetch_user(tenant_id, user_id)
```

## Casos Reais e Cenários de Produção

### Cenário 1: Queda Total do Banco Principal por Cache Stampede às 00:00
- **Sintoma:** Todo dia à meia-noite, a latência da API saltava de `20ms` para `12s` e o PostgreSQL atingia 100% de CPU por 3 minutos.
- **Causa Raiz:** Um job noturno populava 50 mil chaves de catálogo no Redis com `EX 86400` exato (sem jitter). Às 00:00, todas expiravam no mesmo segundo e milhares de requisições simultâneas disparavam queries idênticas ao PostgreSQL.
- **Resolução:** Adição de jitter aleatório (`86400 + random.randint(0, 7200)`) na escrita do cache + proteção com *singleflight* na leitura para chaves quentes. Os picos da meia-noite desapareceram completamente.

### Cenário 2: Recall Zero em Busca Vetorial Multi-Tenant no `pgvector`
- **Sintoma:** Clientes menores (com < 1% dos documentos na tabela compartilhada) recebiam `0` resultados em buscas RAG, mesmo quando o documento exato existia na base.
- **Causa Raiz:** O índice HNSW global retornava os top `ef_search=40` vizinhos mais próximos de **todos** os tenants e só depois aplicava o `WHERE tenant_id = $1` (post-filtering). Como os 40 vizinhos pertenciam a tenants maiores, todos eram descartados.
- **Resolução:** Atualização para `pgvector >= 0.8.0` com `SET hnsw.iterative_scan = strict_order;` + particionamento da tabela por `tenant_id` (ou filtro nativo HNSW no Qdrant com payload index `is_tenant: true`), elevando o `Recall@10` de `0%` para `96%` em tenants pequenos.

## Edge Cases e Armadilhas Críticas

1. **Misturar Cache e Filas/Sessões na Mesma Instância Redis:** Se a memória encher e `maxmemory-policy` for `allkeys-lru`, o Redis pode evictar chaves de sessão, locks ou streams críticos silenciosamente. **Solução:** Separar instâncias (ou clusters) físicas: uma para cache efêmero (`allkeys-lru`) e outra para estado/filas (`noeviction`).
2. **Big Keys (> 1MB ou > 100k elementos em Hash/Set):** Deletar ou serializar uma única chave gigante bloqueia a thread única do Redis por dezenas/centenas de milissegundos. **Solução:** Quebrar coleções grandes em buckets, monitorar com `redis-cli --bigkeys` e usar `UNLINK` (assíncrono) em vez de `DEL`.
3. **Distributed Lock no Redis Quebrando sob GC Pause:** Um worker adquire o lock com TTL de 5s, sofre uma pausa de GC/rede de 7s, o lock expira, outro worker entra na seção crítica e ambos escrevem simultaneamente. **Solução:** Usar **fencing tokens** monotônicos validados pelo recurso de destino (ex.: `WHERE version < $token` no banco) e liberar lock apenas se o valor do token bater (script Lua atômico).
4. **Dimensão e Normalização de Embeddings Inconsistentes:** Comparar vetores gerados por modelos diferentes ou usar distância Euclidiana (`<->`) quando o modelo foi treinado para cosseno (`<=>`) degrada silenciosamente a relevância sem lançar erro. **Solução:** Validar `dim` e `model_version` no pipeline de ingestão e consulta.
5. **Redis Streams Sem `MAXLEN ~`:** Streams crescem indefinidamente até consumir 100% da RAM se não forem aparados. **Solução:** Sempre usar `XADD stream MAXLEN ~ 100000 * ...` e monitorar `XPENDING` para reprocessar mensagens de consumidores mortos (`XAUTOCLAIM`).
6. **Invalidação de Cache Antes do Commit no DB:** Deletar a chave do Redis antes de `COMMIT` no banco permite que outra requisição concorrente leia o dado antigo do DB e repopule o cache com valor obsoleto (*stale cache*). **Solução:** Invalidar o cache **após** o `COMMIT` bem-sucedido (ou via CDC/Outbox).

## Métricas de Sucesso
- Cache hit ratio `>= 85%` em endpoints de leitura intensiva
- Recall@10 `>= 90%` em buscas vetoriais com latência `p95 < 100ms`

## Referências
- [pgvector — Open-source vector similarity search for Postgres](https://github.com/pgvector/pgvector)
- [Redis Best Practices & Memory Optimization](https://redis.io/docs/latest/)
