# Database Query Tuning & Indexing Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Fase 1: Diagnóstico & Plano de Execução
- [ ] Coletar o plano real com `EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)` em ambiente com volume representativo (nunca confiar apenas em `EXPLAIN` sem `ANALYZE`).
- [ ] Inspecionar `shared hit` + `shared read` (buffers lidos), `Rows Removed by Filter`, `Sort Method: external merge Disk` e divergências graves entre `estimated rows` e `actual rows`.
- [ ] Consultar `pg_stat_statements` para priorizar queries por **tempo total acumulado** (`total_exec_time`), não apenas por latência máxima isolada.
- [ ] Verificar se as estatísticas do planejador estão atualizadas (`ANALYZE tabela;` e configuração de `autovacuum_analyze_scale_factor`).

### Fase 2: Design de Índices & Reescrita de Queries
- [ ] Aplicar a regra **ESR (Equality → Sort → Range)** na ordenação de colunas de índices compostos (ex.: `(tenant_id, status, created_at DESC)`).
- [ ] Preferir **Partial Indexes** (`WHERE deleted_at IS NULL` ou `WHERE status = 'pending'`) para reduzir tamanho do índice em memória e custo de escrita.
- [ ] Utilizar **Covering Indexes (`INCLUDE (...)`)** em consultas críticas de alta frequência para habilitar *Index-Only Scan*.
- [ ] Garantir que toda coluna filtrada em `WHERE` seja *SARGable* (sem funções como `DATE(created_at) = ...` ou `LOWER(email) = ...` sem índice funcional equivalente).
- [ ] Substituir `OFFSET` profundo por **Keyset/Cursor Pagination** (`(created_at, id) < ($1, $2)`) e eliminar `SELECT *` em tabelas largas.

### Fase 3: Operação Segura em Produção & Manutenção
- [ ] Criar e remover índices em produção exclusivamente com `CREATE INDEX CONCURRENTLY` / `DROP INDEX CONCURRENTLY` + `lock_timeout` curto.
- [ ] Auditar índices não utilizados (`pg_stat_user_indexes` com `idx_scan = 0`) e índices redundantes (ex.: índice em `(a)` quando já existe `(a, b)`) para reduzir overhead de `INSERT`/`UPDATE`.
- [ ] Avaliar particionamento declarativo (por range de data ou hash de `tenant_id`) quando tabelas ultrapassarem ~50–100M linhas ou quando retenção exigir `DROP TABLE` instantâneo em vez de `DELETE` em massa.
- [ ] Validar em testes de integração/CI que endpoints de listagem executam número constante de queries `O(1)` (zero regressões N+1).

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Não-SARGable, `OFFSET` profundo, `SELECT *` e lock em produção)
```sql
-- Bloqueia escritas na tabela inteira durante a criação do índice!
CREATE INDEX idx_orders_created ON orders (created_at);

-- Query lenta: função na coluna impede uso do índice,
-- SELECT * traz colunas JSONB enormes e OFFSET 50000 lê e descarta 50k linhas
SELECT *
FROM orders
WHERE tenant_id = $1
  AND LOWER(status) = 'paid'
  AND DATE(created_at) >= '2026-01-01'
ORDER BY created_at DESC
OFFSET 50000 LIMIT 50;
```

### ✅ Sênior (Índice Composto Parcial CONCURRENTLY, SARGable e Keyset Pagination)
```sql
-- Zero lock de escrita; índice pequeno cobrindo apenas pedidos pagos
CREATE INDEX CONCURRENTLY idx_orders_tenant_paid_created_id
    ON orders (tenant_id, created_at DESC, id DESC)
    INCLUDE (total_cents, currency)
    WHERE status = 'paid';

-- Index-Only Scan com tempo constante O(log N) em qualquer página
SELECT id, total_cents, currency, created_at
FROM orders
WHERE tenant_id = $1
  AND status = 'paid'
  AND created_at >= TIMESTAMPTZ '2026-01-01 00:00:00+00'
  AND (created_at, id) < ($2, $3)
ORDER BY created_at DESC, id DESC
LIMIT 50;
```

## Casos Reais e Cenários de Produção

### Cenário 1: CPU em 100% no PostgreSQL por Paginação `OFFSET` de Robôs/Clientes
- **Sintoma:** O banco primário atingiu 100% de CPU e `p95` saltou de `18ms` para `4.8s` durante um job de sincronização de clientes que percorria 2 milhões de faturas paginando de 100 em 100.
- **Causa Raiz:** `OFFSET 1500000 LIMIT 100` forçava o PostgreSQL a ler, ordenar e descartar 1.500.100 linhas a cada requisição, gerando leitura massiva de buffers (`shared read > 120.000`).
- **Resolução:** Migração do endpoint para *Keyset Pagination* com cursor opaco base64 `(created_at, id)` e criação de índice composto `(tenant_id, created_at DESC, id DESC)` via `CONCURRENTLY`. A latência estabilizou em `3.5ms` constantes da primeira à última página, e a CPU caiu para `12%`.

### Cenário 2: `CREATE INDEX` Sem `CONCURRENTLY` Derrubou o Checkout por 4 Minutos
- **Sintoma:** Durante um deploy em horário comercial, todas as requisições de escrita (`POST /orders`) travaram até dar timeout, esgotando o pool de conexões da aplicação.
- **Causa Raiz:** A migration executou `CREATE INDEX idx_orders_user ON orders (user_id);` em uma tabela de 45M linhas, adquirindo `SHARE` lock que bloqueia `INSERT`/`UPDATE`/`DELETE` por toda a duração do build do índice.
- **Resolução:** Adoção obrigatória de `CREATE INDEX CONCURRENTLY` fora de blocos transacionais (`BEGIN/COMMIT`), acompanhada de `SET lock_timeout = '3s'` e linter automático em CI (Squawk / Strong Migrations) bloqueando DDL perigoso.

## Edge Cases e Armadilhas Críticas

1. **Coerção Implícita de Tipos Anulando o Índice:** Comparar coluna `VARCHAR` com parâmetro numérico (ou `TIMESTAMP` sem timezone com `TIMESTAMPTZ`) pode impedir o uso do índice B-Tree. **Solução:** Garantir que o tipo do parâmetro bindado no driver/ORM seja idêntico ao tipo da coluna.
2. **Índices `INVALID` Após Falha de `CONCURRENTLY`:** Se `CREATE INDEX CONCURRENTLY` falhar (ex.: deadlock ou violação de `UNIQUE`), o PostgreSQL deixa o índice marcado como `INVALID` no catálogo — ele não é usado em leituras, mas continua custando escrita! **Solução:** Verificar `pg_index WHERE NOT indisvalid`, dropar com `DROP INDEX CONCURRENTLY` e recriar.
3. **Estatísticas Desatualizadas em Colunas Correlacionadas:** O planejador assume independência entre colunas (`cidade = 'SP' AND estado = 'SP'`), subestimando drasticamente a cardinalidade e escolhendo `Nested Loop` errado. **Solução:** Criar estatísticas multivariadas com `CREATE STATISTICS s_loc (dependencies, ndistinct) ON cidade, estado FROM enderecos; ANALYZE enderecos;`.
4. **`LIKE '%termo%'` Não Usa B-Tree Padrão:** B-Tree só acelera busca por prefixo (`'termo%'` com `text_pattern_ops`). **Solução:** Usar `pg_trgm` com índice GIN (`USING GIN (name gin_trgm_ops)`) para busca por substring ou `tsvector` para Full-Text Search.
5. **Bloat de Índice e Perda de *Index-Only Scan*:** Mesmo com Covering Index, se o `autovacuum` estiver atrasado, o *Visibility Map* fica desatualizado e o PostgreSQL faz `Heap Fetches` constantes, anulando o ganho. **Solução:** Monitorar `Heap Fetches` no `EXPLAIN ANALYZE` e ajustar `autovacuum_vacuum_scale_factor` (ex.: `0.02`) em tabelas muito atualizadas.
6. **Chaves Estrangeiras Sem Índice no PostgreSQL:** O PostgreSQL **não** cria índice automaticamente em colunas de `FOREIGN KEY`. Ao deletar um registro pai, o banco faz `Seq Scan` na tabela filha inteira. **Solução:** Criar índice explícito em toda coluna de FK usada em `JOIN` ou `ON DELETE CASCADE`.

## Métricas de Sucesso
- Redução de `shared hit/read buffers` e eliminação de `Seq Scan` em tabelas > 100k linhas
- `p95` de queries OLTP abaixo de `50ms` e 0 regressões N+1 em endpoints críticos

## Referências
- [Use The Index, Luke!](https://use-the-index-luke.com/)
- [PostgreSQL Documentation — Index Types](https://www.postgresql.org/docs/current/indexes-types.html)
