# SQL & PostgreSQL Mastery Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Métricas de Sucesso
- 0 queries com interpolação de string (SQLi)
- 100% das tabelas financeiras usando `BIGINT` (centavos) ou `NUMERIC` e `TIMESTAMPTZ`

## Referências
- [PostgreSQL Official Documentation](https://www.postgresql.org/docs/current/)
- [Don't Do This — PostgreSQL Wiki](https://wiki.postgresql.org/wiki/Don%27t_Do_This)
