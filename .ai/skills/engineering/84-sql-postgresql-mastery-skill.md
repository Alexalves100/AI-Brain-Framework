# SQL & PostgreSQL Mastery Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Escrever SQL declarativo, legível, seguro e de alta performance em **PostgreSQL**, dominando **CTEs**, **Window Functions** (`ROW_NUMBER`, `LAG`, `SUM() OVER`), **UPSERT** (`ON CONFLICT`), tipos nativos (`TIMESTAMPTZ`, `NUMERIC`, `UUID`, `JSONB`), constraints de integridade no banco e parametrização estrita contra SQL Injection.

## Inputs
- Esquemas relacionais, consultas analíticas/transacionais e requisitos de integridade

## Outputs
- Queries SQL parametrizadas, legíveis e semântica de integridade garantida via constraints (`CHECK`, `UNIQUE`, `FK`)

## Padrões Sênior
- **Tipos Corretos Sempre:** Usar `NUMERIC(12,2)` ou `BIGINT` (centavos) para dinheiro — **nunca** `FLOAT`/`DOUBLE`; usar `TIMESTAMPTZ` (UTC) — nunca `TIMESTAMP` sem timezone.
- **Integridade no Banco:** Aplicar `NOT NULL`, `CHECK`, `FOREIGN KEY` e `UNIQUE` no schema; nunca confiar apenas na validação da aplicação.
- **Window Functions em vez de Self-Joins:** Usar `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)` para "último registro por grupo" com uma única varredura.
- **UPSERT Atômico:** Usar `INSERT ... ON CONFLICT (...) DO UPDATE SET ...` para evitar *race conditions* de check-then-insert.

## Invariantes
- **100% Parametrizado:** Jamais interpolar variáveis em strings SQL; usar exclusivamente placeholders (`$1`, `%s`, `:param`).
- **Sem `SELECT *` em Produção:** Listar explicitamente as colunas necessárias para evitar quebra de contrato e tráfego inútil.

## Interfaces
- `14-database-skill.md` & `75-db-query-tuning-indexing-skill.md` & `77-db-transactions-concurrency-outbox-skill.md`

## Quando Usar
- Em qualquer modelagem relacional, relatório analítico, migração ou consulta PostgreSQL

## Quando NÃO Usar
- Em bancos chave-valor puros sem suporte SQL

## Anti-Patterns
- ❌ Usar `FLOAT` para valores monetários (erros de arredondamento binário)
- ❌ Guardar datas como `VARCHAR` ou `TIMESTAMP` sem fuso horário
- ❌ Concatenar strings para montar cláusulas `WHERE` dinâmicas

## Exemplos

### Exemplo 1: Último Pedido por Cliente com Window Function + CTE
```sql
WITH ranked_orders AS (
    SELECT
        id,
        customer_id,
        total_cents,
        created_at,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at DESC) AS rn
    FROM orders
    WHERE tenant_id = $1
)
SELECT id, customer_id, total_cents, created_at
FROM ranked_orders
WHERE rn = 1;
```

## Checklist Completo de Implementação e Auditoria

### Modelagem, Tipos & Integridade
- [ ] Usar `BIGINT` (centavos) ou `NUMERIC(p, s)` para dinheiro — zero colunas `REAL`/`DOUBLE PRECISION`/`MONEY`.
- [ ] Usar `TIMESTAMPTZ` em 100% das colunas de data/hora (armazenando sempre em UTC) — zero `TIMESTAMP` sem timezone.
- [ ] Definir `NOT NULL`, `CHECK`, `FOREIGN KEY` e `UNIQUE` no schema do banco (não depender apenas de validação na API).
- [ ] Preferir `TEXT` em vez de `VARCHAR(n)` arbitrário no PostgreSQL (com `CHECK (length(col) <= n)` quando houver limite de negócio).

### Queries, Performance & Segurança
- [ ] Garantir 100% das queries parametrizadas (`$1`, `%s`, `:param`) — zero interpolação de string SQL.
- [ ] Eliminar 100% de `SELECT *` em queries de produção; projetar apenas as colunas necessárias.
- [ ] Substituir *self-joins* e subqueries correlacionadas por CTEs e *Window Functions* (`ROW_NUMBER`, `LAG`, `SUM() OVER`).
- [ ] Usar *Keyset Pagination* (`WHERE (created_at, id) < ($1, $2)`) em vez de `OFFSET` alto em tabelas grandes.
- [ ] Usar `INSERT ... ON CONFLICT (...) DO UPDATE` para upserts atômicos sem race condition.

### Operação & Migrações Seguras
- [ ] Analisar toda query crítica com `EXPLAIN (ANALYZE, BUFFERS)` em volume representativo antes do deploy.
- [ ] Criar índices em produção sempre com `CREATE INDEX CONCURRENTLY` para não bloquear escritas.
- [ ] Configurar `lock_timeout` e `statement_timeout` explícitos em migrações e conexões da aplicação.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Self-Join Lento, `SELECT *`, `OFFSET` Alto e `FLOAT` para Dinheiro)
```sql
-- Tabela criada com FLOAT e TIMESTAMP sem timezone (bugs de precisão e fuso)
SELECT *
FROM orders o1
WHERE o1.created_at = (
    SELECT MAX(o2.created_at)
    FROM orders o2
    WHERE o2.customer_id = o1.customer_id
)
ORDER BY o1.created_at DESC
LIMIT 20 OFFSET 50000; -- Lê e descarta 50.000 linhas a cada página!
```

### ✅ Sênior (Window Function, Projeção Explícita, Keyset Pagination e Parametrizado)
```sql
WITH latest_orders AS (
    SELECT
        id,
        customer_id,
        total_cents,
        created_at,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY created_at DESC, id DESC
        ) AS rn
    FROM orders
    WHERE tenant_id = $1
)
SELECT id, customer_id, total_cents, created_at
FROM latest_orders
WHERE rn = 1
  AND (created_at, id) < ($2::timestamptz, $3::uuid)
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

## Casos Reais e Cenários de Produção

### Cenário 1: Travamento Total da Tabela `orders` Durante Deploy de Migração
- **Sintoma:** Um deploy adicionou uma coluna com `ALTER TABLE orders ADD COLUMN status TEXT NOT NULL DEFAULT 'pending'` seguido de `CREATE INDEX idx_orders_status ON orders(status)`, travando todas as requisições de escrita por 8 minutos.
- **Causa Raiz:** `CREATE INDEX` sem `CONCURRENTLY` adquire `SHARE` lock bloqueando `INSERT`/`UPDATE`/`DELETE` enquanto lê a tabela inteira; além disso, sem `lock_timeout`, o `ALTER TABLE` ficou na fila bloqueando todas as queries subsequentes.
- **Resolução:** Sempre definir `SET lock_timeout = '3s';` em migrações, usar `CREATE INDEX CONCURRENTLY` fora de bloco transacional e adicionar constraints em duas fases (`NOT VALID` -> `VALIDATE CONSTRAINT`).

### Cenário 2: Divergência de Centavos em Relatório Financeiro
- **Sintoma:** O fechamento mensal apresentava diferença de R\$ 0,03 a R\$ 0,17 entre a soma dos itens e o total faturado.
- **Causa Raiz:** A coluna `amount` era `DOUBLE PRECISION` (`0.1 + 0.2 = 0.30000000000000004`) e os arredondamentos aconteciam em pontos diferentes entre Python e PostgreSQL.
- **Resolução:** Migrar colunas monetárias para `BIGINT` (em centavos) ou `NUMERIC(14, 2)` com `CHECK (total_cents >= 0)` e centralizar regras de arredondamento determinístico.

## Edge Cases e Armadilhas Críticas
1. **`NULL` em `UNIQUE` constraints:** No SQL padrão (e Postgres < 15), múltiplos `NULL`s são considerados distintos em uma constraint `UNIQUE`! Se quiser permitir apenas um `NULL` por grupo, use `UNIQUE NULLS NOT DISTINCT` (Postgres 15+) ou índice único parcial (`WHERE col IS NULL`).
2. **`NOT IN (subquery)` retornando 0 linhas com `NULL`:** Se a subquery dentro de `NOT IN` retornar um único `NULL`, a expressão inteira avalia para `UNKNOWN` e nenhuma linha é retornada. Prefira sempre `NOT EXISTS (SELECT 1 FROM ...)`.
3. **Funções na coluna do `WHERE` invalidando índice:** `WHERE LOWER(email) = $1` ou `WHERE DATE(created_at) = '2026-01-01'` impede o uso do índice B-Tree normal. Use intervalo (`created_at >= '2026-01-01' AND created_at < '2026-01-02'`) ou índice funcional (`ON users (LOWER(email))`).
4. **CTE como barreira de otimização:** Embora o Postgres 12+ faça *inline* de CTEs não-recursivas referenciadas uma vez, CTEs com `MATERIALIZED` ou referenciadas múltiplas vezes materializam todo o resultado em memória/disco. Verifique no `EXPLAIN ANALYZE`.
5. **Chave estrangeira sem índice na tabela filha:** PostgreSQL **não** cria índice automaticamente em colunas `FOREIGN KEY`. Deletar ou atualizar o pai pode disparar `Seq Scan` na tabela filha inteira, travando a operação. Sempre indexe colunas de FK.
6. **Contagem lenta com `SELECT COUNT(*)`:** Devido ao MVCC, `COUNT(*)` em tabelas com milhões de linhas exige varredura completa do índice/tabela. Para estimativas de UI, use `reltuples` de `pg_class` ou contadores materializados.

## Métricas de Sucesso
- 0 queries com interpolação de string (SQLi)
- 100% das tabelas financeiras usando `BIGINT` (centavos) ou `NUMERIC` e `TIMESTAMPTZ`

## Referências
- [PostgreSQL Official Documentation](https://www.postgresql.org/docs/current/)
- [Don't Do This — PostgreSQL Wiki](https://wiki.postgresql.org/wiki/Don%27t_Do_This)
