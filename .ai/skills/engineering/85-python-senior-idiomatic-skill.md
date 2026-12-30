# Python Senior Idiomatic & Performance Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Escrever **Python 3.10+ sênior** com tipagem estática rigorosa (`typing`, `Protocol`, `dataclass(frozen=True, slots=True)`), gerenciamento moderno de dependências (`pyproject.toml` + `uv`), `asyncio` sem bloqueio, iteradores/geradores para eficiência de memória e aderência total ao `CleanCodeEngine` e `SeniorGuidelines` do framework.

## Inputs
- Módulos Python, `pyproject.toml`, assinaturas de API e gargalos de CPU/memória

## Outputs
- Código Python idiomático, tipado, testável, com baixa complexidade ciclomática e zero *code smells*

## Padrões Sênior
- **Tipagem Estrita:** Anotar todos os parâmetros e retornos; usar `Protocol` para duck typing estrutural, `Final` para constantes e `TypeAlias` para clareza.
- **Imutabilidade & Memória:** Preferir `@dataclass(frozen=True, slots=True)` para DTOs e Value Objects.
- **Context Managers:** Garantir liberação determinística de arquivos, conexões e locks via `with` / `contextlib.contextmanager`.
- **Evitar Armadilhas Clássicas:** Nunca usar argumento default mutável (`def f(items=[])`); usar `None` + `items = items or []`; nunca usar `except:` nu (sempre capturar exceções específicas).
- **Tooling Moderno:** `ruff` (lint + format), `mypy` / `pyright` (typecheck), `pytest` e `uv` para ambientes reproduzíveis.

## Invariantes
- **Zero `except:` Genérico Silencioso:** Toda exceção capturada deve ser específica e tratada ou logada com contexto.
- **Funções Coesas:** Funções com `<= 30–40` linhas, `<= 3` níveis de aninhamento (preferir *guard clauses* / *early return*).
- **Zero Argumento Default Mutável:** Proibido `list`, `dict` ou `set` como valor default de parâmetro.

## Interfaces
- `framework/engines/clean_code.py` (`clean_code_audit` no MCP)
- `framework/standards/senior_guidelines.py` & `framework/analyzers/code_smells.py`

## Quando Usar
- Em todo desenvolvimento Python no AI-Brain-Framework, APIs FastAPI/Django, CLIs, automações e pipelines de IA

## Quando NÃO Usar
- Em módulos escritos em outras linguagens

## Anti-Patterns
- ❌ `def add_item(item, bucket=[]):` (estado compartilhado entre chamadas)
- ❌ `try: ... except Exception: pass` (engole falhas silenciosamente)
- ❌ Aninhamento de 5 `if`s em vez de *early return*

## Exemplos

### Exemplo 1: Guard Clauses + Dataclass Imutável com `slots=True`
```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Discount:
    percent: float

    def apply(self, amount_cents: int) -> int:
        if amount_cents < 0:
            raise ValueError("amount_cents must be non-negative")
        if not 0.0 <= self.percent <= 100.0:
            raise ValueError("percent must be between 0 and 100")
        return round(amount_cents * (1.0 - self.percent / 100.0))
```

## Checklist Completo de Implementação e Auditoria

### Tipagem Estática & Modelagem
- [ ] Anotar 100% dos parâmetros e retornos de funções públicas; evitar `Any` não justificado.
- [ ] Usar `@dataclass(frozen=True, slots=True)` para DTOs e Value Objects (menor uso de RAM e imutabilidade).
- [ ] Usar `Protocol` para abstrações estruturais e `Enum` / `Literal` para conjuntos fechados de valores.
- [ ] Validar dados externos na borda (Pydantic v2 / schema explícito) antes de passá-los ao domínio.

### Controle de Fluxo, Exceções & Recursos
- [ ] Aplicar *guard clauses* / *early return* mantendo aninhamento `<= 3` níveis e funções com `<= 35` linhas.
- [ ] Garantir zero argumentos default mutáveis (`list`, `dict`, `set`) e zero `except:` nu ou `except Exception: pass`.
- [ ] Encadear exceções com `raise DomainError(...) from exc` preservando o traceback original.
- [ ] Gerenciar arquivos, locks e conexões exclusivamente com *Context Managers* (`with` / `async with`).

### Performance, Async & Tooling Moderno
- [ ] Usar geradores (`yield`) e expressões geradoras para processar streams ou arquivos grandes sem carregar tudo em RAM.
- [ ] Nunca chamar I/O síncrono (`requests`, `time.sleep`, `open` pesado) dentro de `async def` sem `asyncio.to_thread`.
- [ ] Manter `pyproject.toml` + `uv.lock` como fonte única de dependências; validar no CI com `ruff check`, `ruff format --check`, `mypy` e `pytest`.
- [ ] Rodar `clean_code_audit` (MCP) garantindo score `>= 90/100` nos módulos alterados.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Default Mutável, Aninhamento Profundo, `except: pass` e Sem Tipagem)
```python
def process_items(items, errors=[]):  # BUG: lista compartilhada entre chamadas!
    results = []
    for item in items:
        if item is not None:
            if "price" in item:
                if item["price"] > 0:
                    try:
                        results.append(round(item["price"] * 1.1, 2))
                    except Exception:
                        pass  # engole erro silenciosamente!
                else:
                    errors.append("invalid price")
    return results, errors
```

### ✅ Sênior (Tipado, Imutável, Guard Clauses, Sem Estado Compartilhado)
```python
from collections.abc import Iterable
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class PricedItem:
    sku: str
    price_cents: int

def apply_tax_cents(
    items: Iterable[PricedItem],
    tax_bps: int = 1_000,  # 10% em basis points inteiros
) -> tuple[list[int], list[str]]:
    results: list[int] = []
    errors: list[str] = []

    for item in items:
        if item.price_cents <= 0:
            errors.append(f"{item.sku}: price_cents must be positive")
            continue
        results.append((item.price_cents * (10_000 + tax_bps)) // 10_000)

    return results, errors
```

## Casos Reais e Cenários de Produção

### Cenário 1: Vazamento de Dados Entre Tenants por Argumento Default Mutável
- **Sintoma:** Em uma API FastAPI, relatórios de um cliente começaram a exibir registros acumulados de requisições anteriores de outros tenants.
- **Causa Raiz:** Uma função auxiliar tinha `def build_report(tenant_id: str, filters: dict = {}):` e mutava `filters["tenant_id"] = tenant_id` junto com chaves de paginação no mesmo dicionário criado uma única vez no import do módulo.
- **Resolução:** Trocar o default para `filters: Mapping[str, str] | None = None`, criar cópia local `effective = dict(filters or {})` e ativar a regra `B006` (*mutable-argument-default*) no `ruff`.

### Cenário 2: OOMKill em Worker Python Processando CSV de 4 GB
- **Sintoma:** Um worker de importação com 2 GB de limite de RAM morria com `SIGKILL` (OOM) ao processar arquivos CSV grandes.
- **Causa Raiz:** O código fazia `rows = list(csv.DictReader(f))` carregando milhões de dicts inteiros na memória antes de começar o processamento em lote.
- **Resolução:** Refatorar para pipeline *streaming* com geradores (`itertools.batched` no Python 3.12+) e `@dataclass(slots=True)`, reduzindo o pico de RAM de > 3,5 GB para ~45 MB constantes.

## Edge Cases e Armadilhas Críticas
1. **Late Binding em Closures dentro de Loops:** `[lambda: i for i in range(3)]` produz três funções que retornam `2`, pois `i` é resolvido na execução, não na criação. Capture o valor com argumento default (`lambda i=i: i`) ou `functools.partial`.
2. **`asyncio.create_task()` sem guardar referência:** O garbage collector do Python pode coletar e cancelar uma task em execução se nenhuma referência forte for mantida! Guarde tasks em um `set` com `task.add_done_callback(tasks.discard)` ou use `asyncio.TaskGroup`.
3. **Cópia rasa (`copy()`) em estruturas aninhadas:** `dict.copy()` e `list.copy()` copiam apenas o primeiro nível; mutar listas/dicts internos altera o original. Use `copy.deepcopy()` ou estruturas imutáveis (`tuple`, `frozenset`, `dataclass(frozen=True)`).
4. **Comparar `bool` com `is` vs `==` e `isinstance(True, int)`:** Em Python, `bool` herda de `int` (`isinstance(True, int) == True` e `True == 1`). Ao validar tipos numéricos de JSON, verifique `not isinstance(v, bool) and isinstance(v, int)`.
5. **Re-usar um Generator já exaurido:** Iterar duas vezes sobre um gerador retorna vazio na segunda vez sem levantar erro, causando bugs silenciosos em logs ou validações. Converta explicitamente para `tuple` quando precisar de múltiplas passagens.
6. **`float` e `round()` (Banker's Rounding):** `round(2.5)` em Python retorna `2` (arredondamento para o par mais próximo), não `3`. Para finanças, use sempre `int` (centavos) ou `decimal.Decimal` com modo de arredondamento explícito (`ROUND_HALF_UP`).

## Métricas de Sucesso
- Score `>= 90/100` no `clean_code_audit` (MCP)
- `ruff check` e `mypy` com 0 erros

## Referências
- [PEP 8 — Style Guide for Python Code](https://peps.python.org/pep-0008/)
- [Fluent Python — Luciano Ramalho](https://www.fluentpython.com/)
