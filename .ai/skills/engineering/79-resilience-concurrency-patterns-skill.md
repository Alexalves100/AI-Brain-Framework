# Resilience & Concurrency Patterns Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Timeouts & Orçamento de Latência
- [ ] Auditar 100% das chamadas HTTP, gRPC, SQL, Redis e LLM garantindo `connect_timeout` e `read_timeout` explícitos.
- [ ] Configurar *deadline propagation* (orçamento total de tempo do request) para que retries não ultrapassem o SLA do cliente.
- [ ] Garantir que o timeout do pool de conexões seja menor que o timeout do endpoint HTTP que o consome.

### Retries, Idempotência & Jitter
- [ ] Restringir retries estritamente a erros transitórios (`429`, `502`, `503`, `504`, `TimeoutError`, reset de conexão) — nunca em `400/401/403/404/422`.
- [ ] Aplicar *Exponential Backoff* com **Full Jitter** e respeitar o header `Retry-After` quando presente.
- [ ] Exigir `Idempotency-Key` em toda operação não-idempotente (`POST`, cobranças, envio de webhooks) antes de habilitar retry automático.
- [ ] Limitar a taxa global de retries (*Retry Budget*, ex.: máximo 10% do volume de requests) para evitar tempestade de retries (*Retry Storm*).

### Isolamento, Concorrência & Ciclo de Vida
- [ ] Isolar dependências externas lentas ou instáveis com *Bulkheads* (semáforos ou pools de conexão/thread dedicados por serviço).
- [ ] Configurar *Circuit Breaker* com janela deslizante, taxa mínima de amostras e transição controlada `Closed -> Open -> Half-Open`.
- [ ] Limitar concorrência em tarefas assíncronas (`asyncio.Semaphore`, worker pools com fila limitada e *backpressure*).
- [ ] Implementar *Graceful Shutdown* capturando `SIGTERM`/`SIGINT`: falhar healthcheck de readiness, drenar requests in-flight e fechar pools ordenadamente.
- [ ] Expor métricas de resiliência (estado do circuit breaker, contagem de retries, tamanho de fila, rejeições por bulkhead).

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Sem Timeout, Retry Cego em Loop Fixo e Concorrência Ilimitada)
```python
import asyncio, httpx

async def fetch_all(urls: list[str]) -> list[str]:
    async def fetch_one(url: str) -> str:
        for _ in range(5):
            try:
                # Sem timeout, cliente recriado por chamada, retry em 400/404, sem jitter
                async with httpx.AsyncClient() as client:
                    resp = await client.get(url)
                    resp.raise_for_status()
                    return resp.text
            except Exception:
                await asyncio.sleep(1.0)  # Thundering herd sincronizado
        raise RuntimeError("failed")

    # 10.000 URLs = 10.000 sockets simultâneos -> esgota file descriptors e derruba o serviço
    return await asyncio.gather(*(fetch_one(u) for u in urls))
```

### ✅ Sênior (Pool Compartilhado, Bulkhead, Timeout Explícito e Full Jitter Seletivo)
```python
import asyncio, random, httpx

TRANSIENT_STATUS = {429, 502, 503, 504}

async def fetch_all(urls: list[str], max_concurrency: int = 20) -> list[str]:
    sem = asyncio.Semaphore(max_concurrency)
    timeout = httpx.Timeout(connect=2.0, read=5.0, write=5.0, pool=2.0)
    limits = httpx.Limits(max_connections=max_concurrency, max_keepalive_connections=max_concurrency)

    async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
        async def fetch_one(url: str) -> str:
            async with sem:
                for attempt in range(4):
                    try:
                        resp = await client.get(url)
                        if resp.status_code in TRANSIENT_STATUS and attempt < 3:
                            retry_after = float(resp.headers.get("Retry-After", 0))
                            delay = max(retry_after, random.uniform(0, 0.25 * (2 ** attempt)))
                            await asyncio.sleep(delay)
                            continue
                        resp.raise_for_status()
                        return resp.text
                    except (httpx.TimeoutException, httpx.ConnectError):
                        if attempt == 3:
                            raise
                        await asyncio.sleep(random.uniform(0, 0.25 * (2 ** attempt)))
                raise RuntimeError("Unreachable")

        return await asyncio.gather(*(fetch_one(u) for u in urls))
```

## Casos Reais e Cenários de Produção

### Cenário 1: Retry Storm Derrubando Microsserviço em Recuperação
- **Sintoma:** Após uma breve queda de 15 segundos no serviço de autenticação, o tráfego de 2.000 req/s saltou para 18.000 req/s e manteve o serviço fora do ar por 40 minutos mesmo depois de o banco voltar ao normal.
- **Causa Raiz:** Três camadas de microsserviços (Gateway -> BFF -> Core) tinham 3 retries cada sem jitter ($3 \times 3 \times 3 = 27\times$ amplificação de carga) e sem *Circuit Breaker*.
- **Resolução:** Centralizar retries apenas na camada mais próxima da borda (ou com *Retry Budget* de 10%), adicionar *Full Jitter*, propagar *deadline* via header e ativar *Circuit Breaker* com *Half-Open* limitado a 5 probes simultâneos.

### Cenário 2: Esgotamento de Workers por Dependência Secundária Lenta
- **Sintoma:** Uma API de envio de e-mail de terceiros começou a responder em 28 segundos; em 2 minutos, toda a API principal de checkout parou de responder com `504 Gateway Timeout`.
- **Causa Raiz:** O serviço de e-mail compartilhava o mesmo thread pool e timeout de 30s da API crítica de checkout.
- **Resolução:** Desacoplar envio de e-mail via fila assíncrona com *backpressure*, aplicar *Bulkhead* com semáforo dedicado (máx. 10 chamadas simultâneas) e reduzir o `read_timeout` do provedor externo para 3 segundos.

## Edge Cases e Armadilhas Críticas
1. **Timeout ambíguo em escrita (Read Timeout após envio):** Um `ReadTimeout` em `POST /charge` não significa que o servidor não processou a cobrança — ele pode ter debitado e a resposta se perdeu na rede. Nunca faça retry sem `Idempotency-Key` verificada no destino.
2. **Thundering Herd após `Circuit Breaker` fechar:** Se 500 workers detectarem o circuito `Half-Open` simultaneamente, todos disparam de uma vez. Limite `Half-Open` a um número fixo de requisições de teste (ex.: 1 a 3) antes de fechar totalmente.
3. **Cancelamento incompleto em `asyncio.gather`:** Quando uma task falha sem `return_exceptions=True`, tasks irmãs podem continuar rodando em background ou vazar conexões. Use `asyncio.TaskGroup` (Python 3.11+) para concorrência estruturada com cancelamento garantido.
4. **Deadlock por reentrância de Semáforo/Lock:** Uma corrotina que adquire um `asyncio.Semaphore` e chama outra função que tenta adquirir o mesmo semáforo entra em deadlock quando o limite está cheio. Nunca aninhe aquisições do mesmo bulkhead.
5. **Graceful Shutdown ignorado pelo Kubernetes/Load Balancer:** O container recebe `SIGTERM` antes de o endpoint ser removido das tabelas `iptables`/Envoy. Adicione um curto *preStop* sleep (2–5s) ou continue drenando conexões existentes enquanto retorna `503` no readiness probe.
6. **Fila em memória sem limite (*Unbounded Queue*):** `asyncio.Queue()` sem `maxsize` mascara lentidão do consumidor até estourar a RAM com OOMKill. Sempre defina `maxsize` e aplique *backpressure* (`429 Too Many Requests` ou pausa no consumo).

## Métricas de Sucesso
- 0 chamadas I/O sem timeout explícito no codebase
- Recuperação automática de falhas transitórias sem cascata de erros 5xx

## Referências
- [AWS Builders' Library — Timeouts, Retries, and Backoff with Jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [Michael Nygard — Release It!](https://pragprog.com/titles/mnee2/release-it-second-edition/)
