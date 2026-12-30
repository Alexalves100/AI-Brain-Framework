# Database Transactions, Concurrency & Outbox Pattern Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Garantir consistência de dados sob alta concorrência usando corretamente **níveis de isolamento ACID** (`Read Committed`, `Repeatable Read`, `Serializable`), controle de concorrência otimista/pessimista (**OCC** vs `SELECT ... FOR UPDATE SKIP LOCKED`), **chaves de idempotência** e o **Transactional Outbox Pattern** para publicação confiável de eventos sem *dual-write*.

## Inputs
- Fluxos críticos de escrita (pagamentos, estoque, saldos, emissão de eventos, filas de workers)

## Outputs
- Estratégia transacional segura contra *race conditions*, *lost updates*, *deadlocks* e *dual-write*
- Implementação de idempotência e Outbox com entrega *at-least-once*

## Controle de Concorrência

| Técnica | Quando Usar | Exemplo |
| :--- | :--- | :--- |
| **Optimistic Locking (OCC)** | Baixa/média contenção; evita segurar locks longos | `UPDATE accounts SET balance = $1, version = version + 1 WHERE id = $2 AND version = $3` |
| **Pessimistic Locking** | Alta contenção em saldo/estoque | `SELECT * FROM wallets WHERE id = $1 FOR UPDATE` |
| **Fila Segura no DB** | Workers concorrentes consumindo jobs/outbox | `SELECT * FROM outbox WHERE status = 'pending' ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 50` |
| **Transactional Outbox** | Salvar no DB e publicar no Kafka/RabbitMQ atomicamente | Inserir entidade + evento na tabela `outbox` na **mesma transação ACID** |

## Invariantes
- **Zero Dual-Write:** Nunca fazer `db.commit()` seguido de `broker.publish()` fora de uma transação com Outbox/CDC — falha no meio gera estado inconsistente.
- **Transações Curtas:** Nunca chamar APIs HTTP externas ou LLMs dentro de uma transação aberta de banco de dados.
- **Idempotência em Mutações Críticas:** Toda operação financeira ou consumidor de evento deve ser idempotente usando `idempotency_key` com `UNIQUE` constraint.
- **Ordem Consistente de Locks:** Ao bloquear múltiplos registros, sempre ordenar por `id` crescente para prevenir *deadlocks*.

## Interfaces
- `14-database-skill.md` & `38-background-jobs-skill.md` & `79-resilience-concurrency-patterns-skill.md`

## Quando Usar
- Em sistemas financeiros, e-commerce, multi-tenant SaaS, webhooks e arquiteturas orientadas a eventos

## Quando NÃO Usar
- Em operações somente-leitura ou pipelines analíticos batch (OLAP)

## Anti-Patterns
- ❌ Fazer `balance = get_balance(); set_balance(balance - 100)` sem lock nem `version` check (*Lost Update*)
- ❌ Manter transação SQL aberta enquanto aguarda resposta de gateway de pagamento
- ❌ Publicar evento em fila sem Outbox e assumir que a rede nunca falha

## Exemplos

### Exemplo 1: Débito Seguro com Idempotência + Transactional Outbox
```sql
BEGIN;

INSERT INTO idempotency_keys (key, tenant_id, created_at)
VALUES ($1, $2, NOW())
ON CONFLICT (key) DO NOTHING;

UPDATE wallets
SET balance_cents = balance_cents - $3, version = version + 1
WHERE id = $4 AND tenant_id = $2 AND balance_cents >= $3;

INSERT INTO outbox_events (aggregate_id, event_type, payload, status)
VALUES ($4, 'wallet.debited', $5::jsonb, 'pending');

COMMIT;
```

## Checklist Completo de Implementação e Auditoria

### Fase 1: Isolamento, Locks & Consistência
- [ ] Escolher explicitamente o nível de isolamento adequado (`Read Committed` padrão + locks explícitos, `Repeatable Read` para relatórios consistentes, ou `Serializable` com loop de retry para `SQLSTATE 40001`).
- [ ] Eliminar padrões *Read-Modify-Write* sem proteção: usar `UPDATE ... WHERE version = $v` (**OCC**) ou `SELECT ... FOR UPDATE` (**Pessimistic Lock**) em saldos e estoques.
- [ ] Ordenar sempre os IDs em ordem crescente (`ORDER BY id ASC`) antes de adquirir múltiplos locks na mesma transação para eliminar *deadlocks* por inversão de ordem.
- [ ] Garantir que **nenhuma** chamada externa (HTTP, gRPC, e-mail, LLM, fila) ocorra dentro de uma transação SQL aberta.

### Fase 2: Idempotência & Proteção contra Retries
- [ ] Exigir header `Idempotency-Key` (UUID v4/v7) em todos os endpoints de mutação crítica (pagamentos, transferências, criação de pedidos).
- [ ] Persistir `idempotency_keys` com `UNIQUE (tenant_id, key)` na **mesma transação** da mutação de negócio, armazenando o hash do payload e a resposta serializada para retorno determinístico em retries.
- [ ] Tornar todos os consumidores de eventos/webhooks idempotentes via tabela `processed_events (event_id PRIMARY KEY)` para suportar entrega *at-least-once*.

### Fase 3: Transactional Outbox & Operação de Workers
- [ ] Gravar a mudança de estado de negócio e o registro na tabela `outbox_events` na **mesma transação ACID** (zero *dual-write*).
- [ ] Consumir a tabela `outbox_events` usando `SELECT ... FOR UPDATE SKIP LOCKED LIMIT N` (ou Debezium CDC via WAL) para paralelismo seguro sem contenção entre workers.
- [ ] Configurar `idle_in_transaction_session_timeout` (ex.: `15s`) e `statement_timeout` no PostgreSQL para impedir que transações zumbis segurem locks ou bloqueiem o `autovacuum`.
- [ ] Implementar política de retenção/arquivamento na tabela `outbox_events` (particionamento diário ou purga em lotes de eventos publicados) para evitar crescimento infinito e bloat.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Lost Update, Dual-Write e Chamada HTTP dentro da Transação)
```python
# Múltiplas falhas críticas:
# 1. Read-Modify-Write sem lock -> Lost Update sob concorrência
# 2. Chamada HTTP externa dentro da transação -> esgota pool de conexões
# 3. Dual-Write (commit + publish) -> se broker falhar, evento é perdido para sempre
def transfer_funds(db, broker, fraud_api, from_id, to_id, amount):
    with db.transaction():
        sender = db.query("SELECT balance FROM wallets WHERE id = %s", [from_id])
        if sender.balance < amount:
            raise InsufficientFunds()
        fraud_api.check(from_id, to_id, amount)  # HTTP dentro do lock!
        db.execute("UPDATE wallets SET balance = %s WHERE id = %s", [sender.balance - amount, from_id])
        db.execute("UPDATE wallets SET balance = balance + %s WHERE id = %s", [amount, to_id])
    broker.publish("wallet.transferred", {"from": from_id, "to": to_id, "amount": amount})
```

### ✅ Sênior (Validação Externa Prévia, Lock Ordenado, Idempotência e Outbox Atômico)
```python
def transfer_funds(db, fraud_api, tenant_id, idempotency_key, from_id, to_id, amount):
    # 1. Chamadas externas SEMPRE fora da transação SQL
    fraud_api.check(from_id, to_id, amount)

    # 2. Ordem determinística de locks evita deadlocks (A->B vs B->A simultâneos)
    first_id, second_id = sorted([from_id, to_id])

    with db.transaction():
        inserted = db.execute(
            """
            INSERT INTO idempotency_keys (tenant_id, key, created_at)
            VALUES (%s, %s, NOW())
            ON CONFLICT (tenant_id, key) DO NOTHING
            RETURNING key
            """,
            [tenant_id, idempotency_key],
        ).fetchone()
        if not inserted:
            return {"status": "already_processed"}

        # Adquire locks em ordem crescente
        db.execute(
            "SELECT id FROM wallets WHERE id IN (%s, %s) ORDER BY id ASC FOR UPDATE",
            [first_id, second_id],
        )
        updated = db.execute(
            """
            UPDATE wallets
            SET balance_cents = balance_cents - %s, version = version + 1
            WHERE id = %s AND tenant_id = %s AND balance_cents >= %s
            RETURNING id
            """,
            [amount, from_id, tenant_id, amount],
        ).fetchone()
        if not updated:
            raise InsufficientFunds()

        db.execute(
            "UPDATE wallets SET balance_cents = balance_cents + %s, version = version + 1 WHERE id = %s",
            [amount, to_id],
        )
        # 3. Transactional Outbox: evento garantido na mesma transação ACID
        db.execute(
            """
            INSERT INTO outbox_events (aggregate_id, event_type, payload, status)
            VALUES (%s, 'wallet.transferred', %s::jsonb, 'pending')
            """,
            [from_id, json.dumps({"from": from_id, "to": to_id, "amount": amount})],
        )
    return {"status": "ok"}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Saldo Negativo por Race Condition em Cliques Duplos no Pix
- **Sintoma:** Dois cliques rápidos (ou retry automático do app mobile em rede instável) debitaram R$ 500 duas vezes de uma conta que tinha apenas R$ 600, deixando o saldo em `-R$ 400`.
- **Causa Raiz:** O serviço lia `SELECT balance FROM wallets`, validava `balance >= 500` em Python e depois executava `UPDATE wallets SET balance = balance - 500`. Sob `Read Committed`, ambas as transações leram `600` simultaneamente antes de qualquer uma commitar.
- **Resolução:** Inclusão de `CHECK (balance_cents >= 0)` na tabela como última linha de defesa no banco, uso de `UPDATE ... WHERE balance_cents >= $amount` atômico + `Idempotency-Key` com `UNIQUE` constraint.

### Cenário 2: Pedidos Pagos Nunca Enviados para Logística (Falha de Dual-Write)
- **Sintoma:** 0.4% dos pedidos aprovados no banco de dados nunca chegavam ao serviço de expedição via RabbitMQ, exigindo reconciliação manual diária.
- **Causa Raiz:** O serviço fazia `db.commit()` e logo em seguida `rabbitmq.publish(order_paid)`. Quando ocorria um restart do pod ou oscilação de rede entre as duas linhas, o pedido ficava pago no banco mas o evento nunca era publicado.
- **Resolução:** Implementação do **Transactional Outbox Pattern** com worker dedicado lendo `outbox_events` via `FOR UPDATE SKIP LOCKED` e publicando com `event_id` idempotente. A perda de eventos caiu para `0`.

## Edge Cases e Armadilhas Críticas

1. **Deadlock em Transferências Cruzadas (`A -> B` e `B -> A`):** A transação 1 bloqueia `A` e espera `B`; a transação 2 bloqueia `B` e espera `A`. **Solução:** Sempre ordenar os IDs (`sorted([from_id, to_id])`) antes de executar `SELECT ... FOR UPDATE`.
2. **Idempotency-Key Reutilizada com Payload Diferente:** Um bug no cliente envia a mesma `Idempotency-Key` para uma transferência de R$ 100 e depois para R$ 500. **Solução:** Salvar o `SHA-256` do corpo da requisição junto à chave e retornar `422 Unprocessable Entity` / `409 Conflict` se o hash divergir.
3. **Worker do Outbox Publicando Duas Vezes (*At-Least-Once*):** O worker publica no Kafka/RabbitMQ e cai antes de marcar `status = 'published'` no banco. Ao voltar, outro worker republica o mesmo evento. **Solução:** Aceitar que Outbox garante *at-least-once* (nunca *exactly-once* mágico) e tornar todo consumidor estritamente idempotente via `event_id`.
4. **Transação `IDLE IN TRANSACTION` Travando `autovacuum`:** Uma conexão que abre `BEGIN`, sofre exceção não tratada e volta ao pool sem `ROLLBACK` impede o `autovacuum` de limpar tuplas mortas em **todo o banco**, causando bloat severo. **Solução:** Configurar `idle_in_transaction_session_timeout = '15s'` no PostgreSQL e usar sempre context managers (`with db.transaction():`).
5. **Write Skew em `Repeatable Read` (PostgreSQL):** No PostgreSQL, `Repeatable Read` (Snapshot Isolation) previne *Lost Updates* na mesma linha, mas **não** previne *Write Skew* entre linhas diferentes (ex.: dois médicos saem de plantão simultaneamente violando a regra "mínimo 1 médico de plantão"). **Solução:** Usar `SERIALIZABLE` (com retry em `40001`) ou bloquear uma linha pai compartilhada (`SELECT ... FOR UPDATE` no registro do turno).
6. **Contenção de Lock em `FOR UPDATE` em Chaves Estrangeiras:** `SELECT ... FOR UPDATE` adquire lock exclusivo que bloqueia até verificações de FK de outras tabelas filhas. **Solução:** Quando não for alterar colunas da chave primária/única, preferir `SELECT ... FOR NO KEY UPDATE` no PostgreSQL.

## Métricas de Sucesso
- 0 cobranças/débitos duplicados sob retries concorrentes
- 0 eventos perdidos entre banco de dados e message broker

## Referências
- [Martin Kleppmann — Designing Data-Intensive Applications (Cap. 7)](https://dataintensive.net/)
- [Microservices.io — Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html)
