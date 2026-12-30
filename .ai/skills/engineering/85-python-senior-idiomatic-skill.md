# Python Senior Idiomatic & Performance Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Métricas de Sucesso
- Score `>= 90/100` no `clean_code_audit` (MCP)
- `ruff check` e `mypy` com 0 erros

## Referências
- [PEP 8 — Style Guide for Python Code](https://peps.python.org/pep-0008/)
- [Fluent Python — Luciano Ramalho](https://www.fluentpython.com/)
