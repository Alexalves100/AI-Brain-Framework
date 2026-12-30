# Database Query Tuning & Indexing Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Diagnosticar e otimizar consultas SQL de alta carga utilizando `EXPLAIN (ANALYZE, BUFFERS)`, escolha correta de estruturas de índice (**B-Tree**, **Composite**, **Partial**, **Covering/INCLUDE**, **GIN**, **GiST**, **BRIN**), eliminação de problemas **N+1**, paginação *keyset/cursor* e particionamento de tabelas grandes.

## Inputs
- Queries SQL lentas, planos `EXPLAIN (ANALYZE, BUFFERS)`, DDL das tabelas e cardinalidade estimada

## Outputs
- Diagnóstico do plano de execução (Seq Scan indevido, Sort em disco, Nested Loop explosivo, Buffers lidos)
- Índices otimizados com `CREATE INDEX CONCURRENTLY` (sem lock de escrita em produção)
- Query reescrita com benchmark antes/depois

## Guia de Escolha de Índices (PostgreSQL)

| Tipo de Índice | Quando Usar | Exemplo |
| :--- | :--- | :--- |
| **B-Tree** | Igualdade (`=`), intervalos (`<`, `>`, `BETWEEN`), `ORDER BY` | `CREATE INDEX idx_orders_tenant_created ON orders (tenant_id, created_at DESC);` |
| **Partial Index** | Subconjunto frequente e pequeno (ex.: `status = 'pending'`) | `CREATE INDEX idx_jobs_pending ON jobs (run_at) WHERE status = 'pending';` |
| **Covering (`INCLUDE`)** | Habilitar *Index-Only Scan* sem buscar na heap | `CREATE INDEX idx_users_email ON users (email) INCLUDE (id, status);` |
| **GIN** | `JSONB`, arrays, Full-Text Search (`tsvector`) | `CREATE INDEX idx_docs_meta ON docs USING GIN (metadata jsonb_path_ops);` |
| **BRIN** | Tabelas gigantes append-only ordenadas por tempo (logs/eventos) | `CREATE INDEX idx_events_ts ON events USING BRIN (created_at);` |

## Invariantes
- **Regra da Igualdade Antes de Intervalo (ESR):** Em índices compostos, colocar colunas de igualdade (`tenant_id = ?`) **antes** de colunas de intervalo/ordenação (`created_at > ?`).
- **Zero Lock em Produção:** Sempre criar/remover índices em tabelas ativas com `CONCURRENTLY`.
- **Keyset Pagination em Listas Grandes:** Substituir `OFFSET 100000` por cursor (`WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC LIMIT 50`).
- **Sem Funções na Coluna Indexada:** Evitar `WHERE LOWER(email) = ...` sem índice funcional correspondente (`ON users (LOWER(email))`).

## Interfaces
- `14-database-skill.md` & `40-database-migration-skill.md` & `16-performance-skill.md`

## Quando Usar
- Quando queries ultrapassarem o orçamento de latência (`p95 > 50–100ms`), em tabelas com milhões de linhas ou ao revisar ORMs

## Quando NÃO Usar
- Em tabelas minúsculas de configuração (< 500 linhas), onde Seq Scan em memória já é mais rápido

## Anti-Patterns
- ❌ `SELECT *` em tabelas largas com colunas `TEXT`/`JSONB` pesadas
- ❌ Criar um índice separado para cada coluna achando que o banco combina todos perfeitamente
- ❌ Paginar milhões de registros com `OFFSET` crescente
- ❌ Executar queries dentro de loops (N+1) em vez de `JOIN` / `IN (...)` / `DataLoader`

## Exemplos

### Exemplo 1: Paginação Keyset + Índice Composto Multi-Tenant
```sql
CREATE INDEX CONCURRENTLY idx_invoices_tenant_created_id
    ON invoices (tenant_id, created_at DESC, id DESC);

SELECT id, amount_cents, status, created_at
FROM invoices
WHERE tenant_id = $1
  AND (created_at, id) < ($2, $3)
ORDER BY created_at DESC, id DESC
LIMIT 50;
```

## Métricas de Sucesso
- Redução de `shared hit/read buffers` e eliminação de `Seq Scan` em tabelas > 100k linhas
- `p95` de queries OLTP abaixo de `50ms` e 0 regressões N+1 em endpoints críticos

## Referências
- [Use The Index, Luke!](https://use-the-index-luke.com/)
- [PostgreSQL Documentation — Index Types](https://www.postgresql.org/docs/current/indexes-types.html)
