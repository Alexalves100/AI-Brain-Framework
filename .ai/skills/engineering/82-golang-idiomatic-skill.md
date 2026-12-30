# Go (Golang) Idiomatic & Concurrency Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Desenvolver serviços de alta performance em **Go** seguindo rigorosamente os idiomatismos da linguagem: propagação de `context.Context`, tratamento explícito e envolvimento de erros (`fmt.Errorf("%w")`, `errors.Is`/`errors.As`), interfaces pequenas no consumidor, concorrência estruturada (`errgroup`, channels) e zero *goroutine leaks*.

## Inputs
- Código `.go`, `go.mod`, requisitos de concorrência, APIs HTTP/gRPC e perfis `pprof`

## Outputs
- Código Go idiomático, formatado (`gofmt`), validado com `-race` e `golangci-lint`

## Padrões Sênior
- **Context Primeiro:** Toda função com I/O ou cancelamento recebe `ctx context.Context` como primeiro parâmetro (nunca armazenar `context` em struct).
- **Erros Explícitos com Contexto:** Envolver erros com `fmt.Errorf("fetch order %s: %w", id, err)`; nunca ignorar erro com `_`.
- **Interfaces Pequenas no Consumidor:** Definir interfaces de 1–3 métodos no pacote que **consome**, não no pacote que implementa (*Accept interfaces, return structs*).
- **Zero Goroutine Leaks:** Toda goroutine criada deve ter condição clara de término via `ctx.Done()` ou fechamento de canal; usar `golang.org/x/sync/errgroup`.

## Invariantes
- **Race Detector Obrigatório no CI:** Todos os testes devem passar com `go test -race ./...`.
- **HTTP Client com Timeout:** Nunca usar `http.DefaultClient` (timeout infinito) em produção; sempre configurar `http.Client{Timeout: ...}`.

## Interfaces
- `79-resilience-concurrency-patterns-skill.md` & `69-zero-trust-mtls-network-skill.md`

## Quando Usar
- Em microsserviços de baixa latência, CLIs, proxies, workers concorrentes e infraestrutura cloud-native

## Quando NÃO Usar
- Em pipelines de ciência de dados/ML onde o ecossistema Python é mandatório

## Anti-Patterns
- ❌ Usar `panic()` para controle de fluxo normal de erro
- ❌ Lançar `go func()` sem mecanismo de cancelamento/espera (vaza memória e goroutines)
- ❌ Criar interfaces gigantes de 20 métodos no pacote de implementação

## Exemplos

### Exemplo 1: Concorrência Segura com `context.Context` e Erro Envolvido
```go
func FetchUser(ctx context.Context, client *http.Client, url string) ([]byte, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return nil, fmt.Errorf("build request: %w", err)
	}
	resp, err := client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("execute request: %w", err)
	}
	defer resp.Body.Close()
	return io.ReadAll(io.LimitReader(resp.Body, 1<<20))
}
```

## Métricas de Sucesso
- `go test -race ./...` e `go vet ./...` 100% verdes
- 0 goroutine leaks sob carga sustentada (`pprof`)

## Referências
- [Effective Go](https://go.dev/doc/effective_go)
- [Google Go Style Guide](https://google.github.io/styleguide/go/)
