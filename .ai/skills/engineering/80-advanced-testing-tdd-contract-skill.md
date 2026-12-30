# Advanced Testing, TDD, Property-Based & Contract Testing Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Estratégia & Design de Testes (TDD / Testing Trophy)
- [ ] Aplicar ciclo *Red -> Green -> Refactor* em toda regra de negócio crítica e correção de bug (teste falha antes do fix).
- [ ] Priorizar testes de comportamento observável (entradas, saídas, eventos, estado persistido) em vez de acoplar mocks a métodos privados.
- [ ] Manter testes unitários puros em memória (< 5ms por teste), sem I/O de rede, disco ou relógio real.
- [ ] Usar *Factories* / *Builders* de dados de teste explícitos em vez de fixtures globais gigantes compartilhadas entre dezenas de testes.

### Property-Based & Contract Testing
- [ ] Escrever testes baseados em propriedades (Hypothesis / fast-check) para parsers, serializadores, cálculos financeiros, criptografia e regras de autorização.
- [ ] Validar invariantes clássicas: *round-trip* (`decode(encode(x)) == x`), idempotência (`f(f(x)) == f(x)`), conservação (soma de saldos) e ausência de crashes em inputs arbitrários.
- [ ] Implementar testes de contrato (OpenAPI schema validation ou Pact) entre produtores e consumidores de APIs e eventos assíncronos.
- [ ] Garantir retrocompatibilidade de contratos no CI: impedir remoção de campos obrigatórios ou mudança silenciosa de tipos.

### Determinismo, Isolamento & Qualidade da Suíte
- [ ] Eliminar 100% de `time.sleep()` em testes; usar relógios injetáveis (`freezegun` / fake clock) e eventos de sincronização determinísticos.
- [ ] Garantir isolamento total entre testes (rodar em ordem aleatória com `pytest-randomly` e em paralelo com `pytest-xdist`).
- [ ] Rodar *Mutation Testing* (`mutmut` / `Stryker`) periodicamente nos módulos de domínio crítico para detectar asserts fracos.
- [ ] Bloquear acesso acidental à internet na suíte de testes (`pytest-socket` / `nock.disableNetConnect()`).

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Testando Mocks, Sem Edge Cases e Flaky com `sleep`)
```python
from unittest.mock import MagicMock
import time

def test_apply_coupon_bad():
    repo = MagicMock()
    repo.save.return_value = True
    service = CheckoutService(repo)
    service.apply_coupon(100, 10)
    time.sleep(0.2)  # flaky e lento
    # Só prova que o mock foi chamado, não valida o valor calculado nem invariantes
    repo.save.assert_called_once()
```

### ✅ Sênior (Property-Based + Comportamento Observável + Determinismo)
```python
from hypothesis import given, strategies as st
import pytest

@given(
    total_cents=st.integers(min_value=0, max_value=10_000_000),
    discount_pct=st.integers(min_value=0, max_value=100),
)
def test_discount_invariants(total_cents: int, discount_pct: int) -> None:
    final_cents = apply_discount(total_cents, discount_pct)
    # Invariantes matemáticas válidas para TODO input possível
    assert 0 <= final_cents <= total_cents
    if discount_pct == 0:
        assert final_cents == total_cents
    if discount_pct == 100:
        assert final_cents == 0

@pytest.mark.parametrize("invalid_pct", [-1, 101, 999])
def test_discount_rejects_out_of_range(invalid_pct: int) -> None:
    with pytest.raises(ValueError, match="between 0 and 100"):
        apply_discount(1000, invalid_pct)
```

## Casos Reais e Cenários de Produção

### Cenário 1: 98% de Cobertura de Linhas, mas Bug Crítico em Produção
- **Sintoma:** Um serviço de cálculo de impostos tinha 98% de *line coverage*, mas cobrou valores negativos em produção quando dois cupons eram acumulados.
- **Causa Raiz:** Os testes unitários mockavam as funções auxiliares e só verificavam `assert result is not None` com um único caso feliz (`valor=100, desconto=10`).
- **Resolução:** Introduzir *Property-Based Testing* com Hypothesis testando combinações arbitrárias de cupons e rodar `mutmut` no módulo fiscal (o mutation score inicial era apenas 38% e subiu para 89% após reforçar os asserts).

### Cenário 2: Quebra Silenciosa Entre Microsserviços Após Deploy
- **Sintoma:** O serviço de Pedidos renomeou o campo JSON `customer_id` para `customerId` e todos os seus testes unitários passaram; em produção, o serviço de Faturamento começou a rejeitar 100% dos eventos.
- **Causa Raiz:** Cada serviço testava apenas contra mocks estáticos escritos manualmente, sem contrato compartilhado verificado no CI.
- **Resolução:** Adotar *Consumer-Driven Contract Testing* (Pact) + validação estrita contra o OpenAPI/JSON Schema versionado no pipeline de PR do produtor antes do merge.

## Edge Cases e Armadilhas Críticas
1. **Falso positivo por mock desatualizado (*Mock Drift*):** Um mock continua retornando o formato antigo de uma API que já mudou. Use `autospec=True` (Python) ou *Contract Tests* / *Fake in-memory* validado pela mesma suíte de contrato da implementação real.
2. **Testes que passam só no fuso horário do dev:** Datas criadas com `datetime.now()` quebram perto da meia-noite UTC ou em mudanças de horário de verão. Sempre fixe `UTC` e injete um `Clock` determinístico.
3. **Vazamento de estado global entre testes:** Variáveis de módulo, caches (`@lru_cache`), singletons ou bancos compartilhados fazem um teste passar isolado e falhar na suíte completa. Rode `pytest --randomly-dont-reorganize` ou `pytest-randomly` no CI.
4. **Snapshot Testing abusivo:** Gerar snapshots de 500 linhas de HTML/JSON leva devs a rodarem `--update-snapshots` sem ler o diff, aprovando regressões. Use snapshots apenas para saídas pequenas, estáveis e legíveis.
5. **Property-Based Testing não reproduzível no CI:** Sem salvar o exemplo que falhou, o bug some na próxima execução. Sempre configure o banco de exemplos do Hypothesis (`.hypothesis/`) ou fixe a `seed` reportada no log do CI em um teste de regressão explícito (`@example(...)`).
6. **Testar com SQLite em vez de PostgreSQL em queries específicas:** SQLite não replica `FOR UPDATE SKIP LOCKED`, `JSONB`, `ARRAY`, nem coerção estrita de tipos do Postgres. Use *Testcontainers* com PostgreSQL real para testes de integração de repositório.

## Métricas de Sucesso
- Taxa de *flakiness* < `0.5%` no CI
- Tempo de execução da suíte unitária < `30s`
- Mutation score `>= 80%` nos módulos de domínio crítico

## Referências
- [Hypothesis — Property-Based Testing for Python](https://hypothesis.readthedocs.io/)
- [Kent C. Dodds — The Testing Trophy](https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications)
