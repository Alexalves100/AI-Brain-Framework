# Resilience & Concurrency Patterns Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Construir sistemas distribuídos e concorrentes resilientes a falhas parciais usando **Timeouts explícitos**, **Retry com Exponential Backoff + Full Jitter**, **Circuit Breaker**, **Bulkhead Isolation**, **Rate Limiting**, **Backpressure** e **Graceful Shutdown**.

## Inputs
- Chamadas de rede (APIs externas, LLMs, DBs, filas), pools de workers e SLAs de latência/disponibilidade

## Outputs
- Clientes resilientes com orçamento de timeout e política de retry segura (apenas para erros transitórios + operações idempotentes)
- Isolamento de falhas (*Bulkhead* / *Circuit Breaker*) evitando falhas em cascata

## Padrões de Resiliência

| Padrão | Problema Resolvido | Regra de Implementação |
| :--- | :--- | :--- |
| **Timeouts** | Threads/workers travados indefinidamente | Definir `connect_timeout` e `read_timeout` em **toda** chamada I/O |
| **Retry + Jitter** | Falhas transitórias (`429`, `502`, `503`, timeout) | Exponential backoff + *Full Jitter*; **nunca** dar retry em `400/401/403/404` |
| **Circuit Breaker** | Esgotar recursos chamando serviço já fora do ar | Abrir circuito após N falhas; testar recuperação em modo *Half-Open* |
| **Bulkhead** | Um serviço lento derrubar todo o pool de threads | Pools/semáforos isolados por dependência externa |
| **Graceful Shutdown** | Corromper requests em voo durante deploy | Capturar `SIGTERM`, parar de aceitar novas conexões, drenar in-flight até timeout |

## Invariantes
- **Zero I/O Sem Timeout:** Toda chamada HTTP, gRPC, DB ou LLM deve ter timeout explícito.
- **Retry Só em Operações Idempotentes:** Nunca repetir `POST /payments` sem `idempotency_key`.
- **Concorrência Limitada:** Nunca disparar `asyncio.gather(*milhares_de_tasks)` sem `asyncio.Semaphore(limit)`.

## Interfaces
- `27-error-handling-skill.md` & `30-rate-limiting-skill.md` & `35-chaos-engineering-skill.md`

## Quando Usar
- Em qualquer integração externa, orquestração de agentes/LLMs, workers assíncronos e microsserviços

## Quando NÃO Usar
- Em funções puras síncronas em memória sem I/O

## Anti-Patterns
- ❌ `requests.get(url)` sem `timeout=` (pode travar o worker para sempre)
- ❌ Retry em loop fixo sem backoff nem jitter (*Thundering Herd* derruba o destino)
- ❌ Ignorar `SIGTERM` matando jobs no meio da escrita

## Exemplos

### Exemplo 1: Exponential Backoff com Full Jitter em Python
```python
import random
import time
from typing import Callable, TypeVar

T = TypeVar("T")

def retry_with_jitter(fn: Callable[[], T], max_attempts: int = 4, base_delay: float = 0.2) -> T:
    for attempt in range(max_attempts):
        try:
            return fn()
        except (TimeoutError, ConnectionError):
            if attempt == max_attempts - 1:
                raise
            cap = base_delay * (2 ** attempt)
            time.sleep(random.uniform(0, cap))
    raise RuntimeError("Unreachable")
```

## Métricas de Sucesso
- 0 chamadas I/O sem timeout explícito no codebase
- Recuperação automática de falhas transitórias sem cascata de erros 5xx

## Referências
- [AWS Builders' Library — Timeouts, Retries, and Backoff with Jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [Michael Nygard — Release It!](https://pragprog.com/titles/mnee2/release-it-second-edition/)
