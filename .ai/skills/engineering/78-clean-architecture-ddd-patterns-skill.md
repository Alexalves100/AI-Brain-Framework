# Clean Architecture, DDD & Design Patterns Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Camada de Domínio (Core)
- [ ] Verificar se o diretório `domain/` possui zero imports de frameworks web, ORMs, drivers de banco ou SDKs de cloud.
- [ ] Substituir primitivos críticos (`str`, `int`, `float`) por Value Objects imutáveis auto-validáveis (`Money`, `TenantId`, `Email`, `Percentage`).
- [ ] Garantir que toda Entity valide suas invariantes no construtor e nos métodos de mutação (nenhum objeto nasce ou transita para estado inválido).
- [ ] Definir fronteiras de Aggregate pequenas: referenciar outros Aggregates apenas por ID, nunca por referência direta de objeto carregado em cascata.
- [ ] Emitir Domain Events explícitos para efeitos colaterais entre Bounded Contexts em vez de acoplar serviços diretamente.

### Camada de Aplicação (Use Cases & Ports)
- [ ] Declarar Ports (`Protocol` / interfaces) no pacote consumidor com apenas os métodos estritamente necessários (*Interface Segregation*).
- [ ] Garantir que cada Use Case execute uma única intenção de negócio com DTOs de entrada/saída explícitos (nunca vazar ORM models para fora).
- [ ] Controlar fronteira transacional (*Unit of Work*) na camada de Aplicação, nunca dentro de Entities ou Controllers HTTP.
- [ ] Avaliar CQRS pragmático: separar queries analíticas/paginadas em *Read Models* leves quando o modelo de escrita exigir joins pesados.

### Adaptadores, Infraestrutura & Governança
- [ ] Mapear explicitamente entidades de domínio <-> modelos de persistência nos Repositórios (evitar herdar `Base` do ORM na Entity).
- [ ] Validar ausência de dependências circulares no grafo de módulos (ex.: `import-linter`, `depcruise` ou `archunit` no CI).
- [ ] Revisar abstrações: remover interfaces com implementação única que não cruzam fronteira de I/O (evitar *over-engineering* em CRUDs triviais).

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Domínio Anêmico + Acoplamento Direto com ORM/HTTP)
```python
# controllers/order_controller.py — mistura HTTP, SQLAlchemy e regra de negócio
def cancel_order(request, db_session):
    order = db_session.query(OrderORM).filter_by(id=request.json["order_id"]).first()
    if not order:
        return {"error": "not found"}, 404
    if order.status == "shipped":
        return {"error": "cannot cancel"}, 400
    order.status = "cancelled"
    order.refund_amount = order.total * 0.9  # float para dinheiro + regra solta
    db_session.commit()
    stripe.Refund.create(charge=order.charge_id, amount=int(order.refund_amount * 100))
    return {"status": "ok"}, 200
```

### ✅ Sênior (Hexagonal + Aggregate com Invariantes + Port)
```python
# domain/order.py — zero dependências externas
from dataclasses import dataclass, field
from enum import Enum

class OrderStatus(str, Enum):
    PAID = "paid"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"

@dataclass(frozen=True)
class Money:
    cents: int
    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValueError("Amount cannot be negative")
    def percentage(self, bps: int) -> "Money":
        return Money((self.cents * bps) // 10_000)

@dataclass
class Order:
    id: str
    total: Money
    status: OrderStatus = OrderStatus.PAID
    events: list[str] = field(default_factory=list)

    def cancel(self) -> Money:
        if self.status is OrderStatus.SHIPPED:
            raise ValueError("Shipped orders cannot be cancelled")
        if self.status is OrderStatus.CANCELLED:
            return Money(0)  # idempotente no domínio
        self.status = OrderStatus.CANCELLED
        refund = self.total.percentage(9_000)  # 90% em basis points inteiros
        self.events.append(f"OrderCancelled:{self.id}")
        return refund
```

## Casos Reais e Cenários de Produção

### Cenário 1: Migração de ORM Travada por Vazamento de Modelos
- **Sintoma:** Uma equipe tentou migrar de SQLAlchemy síncrono para assíncrono (ou trocar o provedor de persistência) e descobriu que 140 arquivos de regra de negócio faziam *lazy loading* implícito (`order.customer.plan.discount`) fora da sessão ativa, causando `DetachedInstanceError` em cascata.
- **Causa Raiz:** As classes ORM eram usadas diretamente como entidades de domínio e retornadas até a camada de apresentação.
- **Resolução:** Introduzir *Anti-Corruption Layer* nos repositórios retornando entidades de domínio puras (`@dataclass`), carregar explicitamente apenas o Aggregate necessário via `selectinload` dentro do adaptador e bloquear imports de `sqlalchemy` em `domain/` via regra de lint no CI.

### Cenário 2: Contenção de Lock por Aggregate Gigante
- **Sintoma:** Em um sistema multi-tenant de faturamento, atualizar um único item de pedido bloqueava todas as faturas do cliente inteiro, gerando timeouts sob concorrência moderada.
- **Causa Raiz:** `Customer` foi modelado como um único Aggregate contendo listas em memória de todos os `Orders` e `Invoices`, forçando lock pessimista ou conflito de versão otimista no registro pai a cada escrita.
- **Resolução:** Quebrar `Customer`, `Order` e `Invoice` em Aggregates independentes ligados apenas por `customer_id`, garantindo consistência eventual entre eles via *Transactional Outbox* e Domain Events.

## Edge Cases e Armadilhas Críticas
1. **Invariante que cruza dois Aggregates:** Nunca tentar travar dois Aggregates na mesma transação distribuída sem necessidade. Prefira consistência eventual com compensação (Saga) ou reavalie se a fronteira do Aggregate foi desenhada no lugar errado.
2. **Domain Events perdidos após falha de commit:** Nunca publicar eventos no broker *antes* do commit do banco, nem ignorar falha de publicação *depois* do commit. Colete eventos na Entity e persista-os na mesma transação usando *Transactional Outbox*.
3. **Igualdade de Entities vs Value Objects:** Entities são comparadas por identidade (`id`), mesmo que atributos mudem; Value Objects são comparados por valor estrutural completo e devem ser imutáveis (`frozen=True`) para serem seguros como chaves de `dict`/`set`.
4. **Validação sintática vs invariante de domínio:** Validar formato de JSON/HTTP pertence à borda (Adapter/Schema); invariantes de negócio (ex.: "pedido enviado não pode ser cancelado") pertencem ao Domínio para valerem igualmente em HTTP, CLI, fila e testes.
5. **Over-abstraction em Queries (Repository retornando `IQueryable`/filtros genéricos):** Criar métodos genéricos `find_by_criteria(dict)` vaza detalhes do banco para a Aplicação. Em leituras complexas, crie um *Query Service* dedicado (CQRS leve) que consulta SQL otimizado diretamente para um DTO de leitura.
6. **Dependência oculta de relógio e aleatoriedade no Domínio:** Chamar `datetime.now()` ou `uuid4()` diretamente dentro de Entities quebra determinismo nos testes. Injete `Clock` e `IdGenerator` (ou passe `now: datetime` como parâmetro do método de domínio).

## Métricas de Sucesso
- 0 dependências de infraestrutura na camada de domínio
- 100% das regras de negócio testáveis em memória em < 5ms sem banco nem rede

## Referências
- [Robert C. Martin — Clean Architecture](https://blog.cleancoder.com/)
- [Eric Evans — Domain-Driven Design](https://www.domainlanguage.com/ddd/)
