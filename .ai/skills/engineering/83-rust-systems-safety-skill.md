# Rust Systems & Memory Safety Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Segurança de Memória, Tipos & Erros
- [ ] Garantir zero `.unwrap()` e `.expect()` em caminhos de produção que lidam com I/O, rede ou input externo.
- [ ] Usar `thiserror` para erros estruturados em bibliotecas/domínio e `anyhow` (com `.context(...)`) na camada de aplicação/binário.
- [ ] Aplicar *Newtype Pattern* (`struct UserId(Uuid)`) e *Typestate Pattern* para tornar estados inválidos irrepresentáveis em tempo de compilação.
- [ ] Documentar 100% dos blocos `unsafe` com comentário `// SAFETY:` provando as invariantes de alinhamento, lifetime e aliasing.

### Performance & Ownership
- [ ] Preferir empréstimos (`&str`, `&[T]`, `Cow<'_, str>`) em assinaturas públicas em vez de exigir `String` ou `Vec<T>` owned sem necessidade.
- [ ] Evitar `.clone()` em hot paths; usar `Arc<str>` / `Bytes` para dados compartilhados imutáveis entre tasks.
- [ ] Pré-alocar coleções quando o tamanho for conhecido (`Vec::with_capacity`, `HashMap::with_capacity`).

### Async / Tokio & Supply Chain
- [ ] Nunca chamar I/O síncrono (`std::fs`, `std::thread::sleep`) ou CPU-bound longo diretamente em tasks Tokio — usar `tokio::fs` ou `tokio::task::spawn_blocking`.
- [ ] Nunca segurar `std::sync::MutexGuard` através de um ponto `.await` (usar bloco curto para liberar o lock ou `tokio::sync::Mutex` se necessário).
- [ ] Rodar `cargo clippy --all-targets --all-features -- -D warnings`, `cargo fmt --check`, `cargo test` e `cargo audit` no CI.
- [ ] Configurar `Cargo.lock` versionado em binários e revisar features habilitadas para evitar inchaço de binário e dependências transitivas desnecessárias.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (`.unwrap()`, Bloqueio no Tokio e `.clone()` Desnecessário)
```rust
use std::sync::{Arc, Mutex};
use std::collections::HashMap;

pub async fn get_or_fetch(
    cache: Arc<Mutex<HashMap<String, String>>>,
    key: String,
    url: String,
) -> String {
    let mut map = cache.lock().unwrap(); // panic se poisoned + segurado através de .await!
    if let Some(val) = map.get(&key) {
        return val.clone();
    }
    std::thread::sleep(std::time::Duration::from_secs(1)); // BLOQUEIA worker thread do Tokio!
    let body = reqwest::get(&url).await.unwrap().text().await.unwrap(); // panics em rede!
    map.insert(key, body.clone());
    body
}
```

### ✅ Sênior (Sem `.unwrap()`, Lock Liberado Antes do `.await` e Erro Tipado)
```rust
use std::collections::HashMap;
use std::sync::{Arc, RwLock};
use thiserror::Error;

#[derive(Debug, Error)]
pub enum FetchError {
    #[error("http request failed: {0}")]
    Http(#[from] reqwest::Error),
    #[error("cache lock poisoned")]
    LockPoisoned,
}

pub async fn get_or_fetch(
    client: &reqwest::Client,
    cache: &Arc<RwLock<HashMap<String, Arc<str>>>>,
    key: &str,
    url: &str,
) -> Result<Arc<str>, FetchError> {
    // Escopo curto: libera o RwLock ANTES de qualquer .await
    if let Some(hit) = cache.read().map_err(|_| FetchError::LockPoisoned)?.get(key) {
        return Ok(Arc::clone(hit));
    }

    let body: Arc<str> = client.get(url).send().await?.error_for_status()?.text().await?.into();

    let mut guard = cache.write().map_err(|_| FetchError::LockPoisoned)?;
    guard.insert(key.to_owned(), Arc::clone(&body));
    Ok(body)
}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Starvation do Runtime Tokio por Compressão Síncrona
- **Sintoma:** Um proxy HTTP em Rust apresentava picos de latência p99 de 15ms para 4.200ms sempre que clientes enviavam payloads grandes para compressão `zstd`.
- **Causa Raiz:** A compressão CPU-bound rodava diretamente dentro de `async fn handle_request`, monopolizando as worker threads do Tokio e impedindo outras tasks de fazerem polling de sockets.
- **Resolução:** Mover a compressão para `tokio::task::spawn_blocking` (ou pool dedicado `rayon` com canal `oneshot`) e limitar a concorrência com `tokio::sync::Semaphore`.

### Cenário 2: Panic em Produção por Indexação Direta de Slice UTF-8
- **Sintoma:** Um serviço de ingestão de logs entrou em crash loop ao truncar mensagens de erro de clientes internacionais com `&msg[..100]`.
- **Causa Raiz:** Em Rust, fatiar `&str` por índice de byte no meio de um caractere UTF-8 multi-byte (ex.: `é`, `🚀`) causa `panic!` imediato.
- **Resolução:** Usar `msg.chars().take(100).collect::<String>()` ou `str::floor_char_boundary(100)` e adicionar testes *property-based* (`proptest`) com strings Unicode arbitrárias.

## Edge Cases e Armadilhas Críticas
1. **Overflow aritmético silencioso em `--release`:** Em `debug`, `u32::MAX + 1` dá panic; em `--release`, ocorre *wrap-around* silencioso! Em cálculos financeiros ou de tamanho, use sempre `checked_add` / `saturating_sub` / `checked_mul`.
2. **Cancelamento de Future no `tokio::select!` (*Cancel Safety*):** Se um branch do `select!` vencer, os outros futures são *dropados* no meio do `.await`. Operações como `AsyncReadExt::read_exact` podem deixar o buffer parcialmente consumido; verifique sempre se o método é *cancel-safe*.
3. **Deadlock com `RwLock` no mesmo thread:** Tentar adquirir `read()` enquanto o mesmo thread já detém `write()` (ou vice-versa) causa deadlock permanente. Mantenha locks em escopos mínimos e nunca chame funções complexas segurando um guard.
4. **`Drop` síncrono em recursos assíncronos:** Rust não possui `AsyncDrop` estável; fechar conexões ou fazer flush assíncrono no `Drop` é impossível sem gambiarra. Exponha um método explícito `pub async fn close(self) -> Result<()>` consumindo `self`.
5. **Comparação de `f64` e `NaN`:** `NaN != NaN` e `f64` não implementa `Eq` nem `Ord`, quebrando ordenações se não tratado. Use `f64::total_cmp` ou inteiros (`i64` em centavos) para finanças.
6. **Stack Overflow por structs grandes em `async fn`:** Variáveis locais mantidas através de `.await` viram campos da state machine do `Future`. Alocar arrays grandes (ex.: `[u8; 65536]`) dentro de uma `async fn` infla a stack; coloque-os em `Box<[u8]>` ou `Vec<u8>`.

## Métricas de Sucesso
- 0 warnings no `cargo clippy -D warnings` e 0 vulnerabilidades no `cargo audit`
- 0 panics em runtime causados por `.unwrap()` em entradas externas

## Referências
- [The Rust Programming Language Book](https://doc.rust-lang.org/book/)
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/)
