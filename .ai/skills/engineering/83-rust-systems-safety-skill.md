# Rust Systems & Memory Safety Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Construir sistemas de altíssima performance e segurança de memória em **Rust**, explorando corretamente *Ownership/Borrowing*, tipos algébricos (`Option`, `Result`), tratamento de erros tipado (`thiserror` em libs, `anyhow` em apps), `async`/Tokio sem bloqueio e `clippy` pedântico com mínimo ou zero `unsafe`.

## Inputs
- Código `.rs`, `Cargo.toml`, `Cargo.lock` e requisitos de latência/memória

## Outputs
- Código Rust seguro, sem `.unwrap()` em produção, auditado com `cargo clippy` e `cargo audit`

## Padrões Sênior
- **Zero `.unwrap()` / `.expect()` em Produção:** Propagar erros com `?`, `map_err` ou `ok_or_else`; reservar `expect()` apenas para invariantes matematicamente garantidas.
- **Borrowing > Cloning:** Preferir `&str`, `&[T]` e `Cow<'_, str>` em vez de `.clone()` indiscriminado em hot paths.
- **Newtype Pattern:** Encapsular primitivos (`struct TenantId(Uuid);`) para impedir troca acidental de argumentos em tempo de compilação.
- **Tokio Sem Bloqueio:** Nunca chamar I/O síncrono pesado ou CPU-bound dentro de tasks `async` sem `tokio::task::spawn_blocking`.

## Invariantes
- **`unsafe` Justificado:** Todo bloco `unsafe` exige comentário `// SAFETY:` explicando exatamente qual invariante garante ausência de UB.
- **Clippy & Audit Limpos:** `cargo clippy --all-targets -- -D warnings` e `cargo audit` devem passar no CI.

## Interfaces
- `62-supply-chain-sbom-skill.md` & `79-resilience-concurrency-patterns-skill.md`

## Quando Usar
- Em engines de alta performance, parsers, proxies, criptografia, WebAssembly e serviços críticos de memória

## Quando NÃO Usar
- Em protótipos descartáveis onde velocidade de iteração supera eficiência de runtime

## Anti-Patterns
- ❌ Espalhar `.unwrap()` e `.clone()` para "vencer o borrow checker"
- ❌ Usar `std::thread::sleep` dentro de uma função `async` no Tokio
- ❌ Misturar `unsafe` sem testes com Miri ou prova de segurança

## Exemplos

### Exemplo 1: Erro Tipado com `Result` e Newtype
```rust
#[derive(Debug)]
pub struct TenantId(String);

#[derive(Debug)]
pub enum DomainError {
    EmptyTenantId,
}

impl TenantId {
    pub fn parse(raw: &str) -> Result<Self, DomainError> {
        let trimmed = raw.trim();
        if trimmed.is_empty() {
            return Err(DomainError::EmptyTenantId);
        }
        Ok(Self(trimmed.to_owned()))
    }
}
```

## Métricas de Sucesso
- 0 warnings no `cargo clippy -D warnings` e 0 vulnerabilidades no `cargo audit`
- 0 panics em runtime causados por `.unwrap()` em entradas externas

## Referências
- [The Rust Programming Language Book](https://doc.rust-lang.org/book/)
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/)
