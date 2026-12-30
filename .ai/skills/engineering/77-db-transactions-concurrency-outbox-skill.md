# Database Transactions, Concurrency & Outbox Pattern Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Métricas de Sucesso
- 0 cobranças/débitos duplicados sob retries concorrentes
- 0 eventos perdidos entre banco de dados e message broker

## Referências
- [Martin Kleppmann — Designing Data-Intensive Applications (Cap. 7)](https://dataintensive.net/)
- [Microservices.io — Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html)
