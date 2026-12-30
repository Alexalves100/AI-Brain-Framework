# Clean Architecture, DDD & Design Patterns Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Aplicar **Clean / Hexagonal Architecture (Ports & Adapters)**, **Domain-Driven Design (DDD)**, princípios **SOLID**, **CQRS** e *Design Patterns* com pragmatismo — mantendo regras de negócio isoladas de frameworks, bancos de dados e detalhes de transporte, sem cair em *over-engineering*.

## Inputs
- Domínio de negócio, requisitos evolutivos, acoplamentos existentes e fronteiras de módulo

## Outputs
- Separação clara entre Camada de Domínio, Aplicação (Use Cases), Portas (Interfaces) e Adaptadores (DB/HTTP/MCP)
- Modelagem de Entities, Value Objects imutáveis e Aggregates com invariantes protegidas

## Camadas e Regras de Dependência

| Camada | Responsabilidade | Pode Depender De |
| :--- | :--- | :--- |
| **Domain** | Entities, Value Objects, Domain Events, invariantes puras | **Nada externo** (apenas stdlib) |
| **Application** | Use Cases, orquestração, Ports (interfaces de repositório/gateway) | Domain |
| **Adapters / Infra** | Repositórios SQL/Redis, controllers HTTP, clientes externos, MCP | Application + Domain |

## Princípios Práticos
- **Value Objects Imutáveis:** Representar `Money`, `Email`, `TenantId`, `CPF` como tipos imutáveis auto-validáveis em vez de `str`/`float` soltos (*Primitive Obsession*).
- **Composição > Herança:** Preferir composição e protocolos/interfaces pequenas (*Interface Segregation*).
- **CQRS Pragmático:** Separar modelos de escrita (com invariantes) de projeções de leitura apenas quando a complexidade de consulta justificar.
- **YAGNI com Fronteiras Limpas:** Não criar 5 interfaces para um CRUD trivial; aplicar DDD completo nos *Core Domains* de alta complexidade.

## Invariantes
- **Regra da Dependência:** O domínio nunca importa SQLAlchemy, FastAPI, Django, Flask ou SDKs de cloud.
- **Sem Dependências Circulares:** O grafo de imports entre módulos deve ser estritamente acíclico (DAG).
- **Invariantes no Construtor:** Um objeto de domínio nunca deve existir em estado inválido.

## Interfaces
- `13-architecture-skill.md` & `46-refactoring-skill.md`
- `framework/engines/clean_code.py` & `framework/standards/senior_guidelines.py`

## Quando Usar
- Ao projetar módulos de negócio complexos, sistemas multi-tenant ou refatorar código legado altamente acoplado

## Quando NÃO Usar
- Em scripts descartáveis de 50 linhas ou ETLs simples de uma única etapa

## Anti-Patterns
- ❌ *Anemic Domain Model* (classes só com getters/setters e toda regra espalhada em `utils.py`)
- ❌ *God Service* de 2.000 linhas misturando SQL, validação HTTP e regra fiscal
- ❌ Criar abstrações genéricas prematuras (`AbstractSingletonProxyFactoryBean`) sem segundo caso de uso real

## Exemplos

### Exemplo 1: Value Object Imutável + Port (Hexagonal)
```python
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Money:
    cents: int
    currency: str = "BRL"

    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValueError("Money amount cannot be negative")

class PaymentGateway(Protocol):
    def charge(self, tenant_id: str, amount: Money, idempotency_key: str) -> str: ...
```

## Métricas de Sucesso
- 0 dependências de infraestrutura na camada de domínio
- 100% das regras de negócio testáveis em memória em < 5ms sem banco nem rede

## Referências
- [Robert C. Martin — Clean Architecture](https://blog.cleancoder.com/)
- [Eric Evans — Domain-Driven Design](https://www.domainlanguage.com/ddd/)
