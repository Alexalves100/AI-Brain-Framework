# Advanced Testing, TDD, Property-Based & Contract Testing Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Elevar a confiabilidade do software além de testes unitários básicos aplicando **TDD (Red-Green-Refactor)**, **Property-Based Testing** (Hypothesis/fast-check), **Contract Testing** (Pact/OpenAPI schema), **Snapshot/Golden Testing** e **Mutation Testing** para garantir que a suíte realmente detecta bugs.

## Inputs
- Especificações funcionais, contratos de API/eventos, regras de domínio e módulos críticos

## Outputs
- Suíte de testes determinística, rápida e sem *flakiness*
- Testes baseados em propriedades para invariantes matemáticas/parsers/segurança
- Testes de contrato entre produtores e consumidores de APIs

## Estratégia de Testes (Testing Trophy)

| Camada | Objetivo | Velocidade |
| :--- | :--- | :--- |
| **Static Analysis** | Tipos (`mypy`/`tsc`), lint (`ruff`/`eslint`), SAST (`SecurityEngine`) | Instantâneo |
| **Unit & Property Tests** | Regras puras, edge cases, invariantes (Hypothesis) | Milissegundos |
| **Integration & Contract** | Banco real (container/SQLite), APIs, contratos OpenAPI/Pact | Segundos |
| **E2E (Jornadas Críticas)** | Apenas fluxos vitais de negócio (login, checkout, criação) | Minutos |

## Invariantes
- **Zero Flaky Tests:** Testes nunca devem depender de `time.sleep()`, relógio do sistema sem mock, ordem de execução ou internet externa.
- **Testar Comportamento, Não Implementação:** Evitar mocks excessivos de métodos privados; testar entradas, saídas e efeitos observáveis.
- **Bug Fix = Teste Primeiro:** Todo bug reportado em produção exige um teste que falha antes da correção e passa depois.

## Interfaces
- `19-testing-skill.md` & `54-api-testing-skill.md` & `70-red-teaming-pentest-skill.md`

## Quando Usar
- Em todo desenvolvimento de features críticas, parsers, motores de cálculo, APIs públicas e refatorações

## Quando NÃO Usar
- Não aplicar Mutation Testing em código gerado automaticamente ou boilerplate trivial

## Anti-Patterns
- ❌ Medir apenas cobertura de linhas (`100% coverage`) com testes sem `assert` significativo
- ❌ Mockar tudo a ponto de o teste só validar o próprio mock
- ❌ Usar `sleep(2)` em testes assíncronos em vez de sincronização determinística

## Exemplos

### Exemplo 1: Property-Based Testing com Hypothesis (Python)
```python
from hypothesis import given, strategies as st

@given(st.text())
def test_encode_decode_roundtrip(text: str):
    encoded = text.encode("utf-8")
    assert encoded.decode("utf-8") == text
```

## Métricas de Sucesso
- Taxa de *flakiness* < `0.5%` no CI
- Tempo de execução da suíte unitária < `30s`
- Mutation score `>= 80%` nos módulos de domínio crítico

## Referências
- [Hypothesis — Property-Based Testing for Python](https://hypothesis.readthedocs.io/)
- [Kent C. Dodds — The Testing Trophy](https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications)
