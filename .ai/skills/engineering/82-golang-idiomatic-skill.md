# Go (Golang) Idiomatic & Concurrency Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Context, Erros & APIs Idiomáticas
- [ ] Passar `ctx context.Context` como primeiro argumento em toda função com I/O, lock ou cancelamento (nunca guardar `ctx` em struct).
- [ ] Envolver erros com contexto usando `fmt.Errorf("operacao %s: %w", id, err)` e inspecionar exclusivamente com `errors.Is` / `errors.As`.
- [ ] Definir interfaces pequenas (1–3 métodos) no pacote consumidor (*Accept interfaces, return structs*).
- [ ] Garantir zero `panic()` para erros esperados de domínio ou I/O; retornar `error` explícito.

### Concorrência & Gestão de Recursos
- [ ] Garantir condição explícita de término para 100% das goroutines (`ctx.Done()` ou fechamento de canal pelo produtor).
- [ ] Usar `golang.org/x/sync/errgroup` (`errgroup.WithContext`) com `SetLimit(n)` para concorrência estruturada e limitada.
- [ ] Sempre fechar `resp.Body.Close()` (drenando o corpo quando necessário para reaproveitar conexões HTTP keep-alive) e `rows.Close()`.
- [ ] Nunca usar `http.DefaultClient` nem `http.ListenAndServe` sem timeouts (`ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`, `IdleTimeout`).

### Qualidade, Testes & Observabilidade
- [ ] Executar `go test -race -count=1 ./...` e `go vet ./...` obrigatoriamente no CI.
- [ ] Rodar `golangci-lint` com linters de segurança e bugs (`errcheck`, `bodyclose`, `contextcheck`, `gosec`, `nilerr`).
- [ ] Implementar *graceful shutdown* com `signal.NotifyContext(ctx, os.Interrupt, syscall.SIGTERM)` e `srv.Shutdown(shutdownCtx)`.
- [ ] Expor `pprof` em porta interna restrita para diagnosticar *goroutine leaks* e alocações em hot paths.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Goroutine Leak, `http.DefaultClient` Sem Timeout e Erro Ignorado)
```go
func FetchPrices(urls []string) []string {
	ch := make(chan string) // canal sem buffer -> vaza goroutines se consumidor sair cedo!
	for _, u := range urls {
		go func() {
			resp, err := http.Get(u) // usa DefaultClient (timeout infinito) e sem ctx!
			if err != nil {
				return // erro engolido silenciosamente; canal trava para sempre!
			}
			body, _ := io.ReadAll(resp.Body) // ignora erro e nunca fecha Body!
			ch <- string(body)
		}()
	}
	var out []string
	for range urls {
		out = append(out, <-ch)
	}
	return out
}
```

### ✅ Sênior (Concorrência Estruturada com `errgroup`, Limite e Contexto)
```go
func FetchPrices(ctx context.Context, client *http.Client, urls []string) ([]string, error) {
	results := make([]string, len(urls))
	g, ctx := errgroup.WithContext(ctx)
	g.SetLimit(10) // bulkhead: máximo 10 requests simultâneos

	for i, u := range urls {
		i, u := i, u
		g.Go(func() error {
			req, err := http.NewRequestWithContext(ctx, http.MethodGet, u, nil)
			if err != nil {
				return fmt.Errorf("build request %s: %w", u, err)
			}
			resp, err := client.Do(req)
			if err != nil {
				return fmt.Errorf("do request %s: %w", u, err)
			}
			defer resp.Body.Close()
			if resp.StatusCode >= 400 {
				return fmt.Errorf("unexpected status %d for %s", resp.StatusCode, u)
			}
			body, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
			if err != nil {
				return fmt.Errorf("read body %s: %w", u, err)
			}
			results[i] = string(body)
			return nil
		})
	}
	if err := g.Wait(); err != nil {
		return nil, err
	}
	return results, nil
}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Vazamento de Memória por Goroutines Presas em Canal Sem Buffer
- **Sintoma:** Um serviço de agregação em Go crescia linearmente em RAM até sofrer OOMKill a cada 6 horas; `pprof/goroutine` mostrava 48.000 goroutines bloqueadas em `chan send`.
- **Causa Raiz:** O handler HTTP retornava cedo quando o `ctx` do cliente expirava, mas as goroutines filhas tentavam enviar o resultado em um `make(chan Result)` sem buffer e sem `select { case <-ctx.Done(): }`.
- **Resolução:** Substituir o padrão manual por `errgroup.WithContext(ctx)` (ou usar canal com buffer suficiente / `select` com `ctx.Done()`) e adicionar teste automatizado com `go.uber.org/goleak`.

### Cenário 2: Esgotamento de Conexões TCP por `resp.Body` Não Drenado
- **Sintoma:** Sob alta carga, um gateway Go abria milhares de conexões em estado `TIME_WAIT` e esgotava portas efêmeras, mesmo usando um `http.Client` compartilhado.
- **Causa Raiz:** Em respostas de erro (`4xx`/`5xx`), o código chamava `resp.Body.Close()` sem ler o restante do corpo; o `http.Transport` do Go não reutiliza conexões keep-alive cujo body não foi lido até `EOF`.
- **Resolução:** Drenar até um limite seguro (`_, _ = io.Copy(io.Discard, io.LimitReader(resp.Body, 4096))`) antes de `resp.Body.Close()` e ajustar `MaxIdleConnsPerHost` no `http.Transport`.

## Edge Cases e Armadilhas Críticas
1. **Interface `nil` com tipo concreto (*Typed Nil*):** Retornar `var err *MyError = nil` em uma função cuja assinatura retorna `error` produz `err != nil` (interface não-nula com ponteiro nulo!). Sempre retorne `nil` literal quando não houver erro.
2. **Data race em `map` concorrente:** Leituras e escritas simultâneas em `map` causam `fatal error: concurrent map read and map write` (não recuperável com `recover()`). Proteja com `sync.RWMutex` ou use `sync.Map` para padrões específicos.
3. **`defer` dentro de loop `for`:** Chamar `defer f.Close()` dentro de um loop só fecha os arquivos quando a função inteira terminar, esgotando file descriptors. Extraia o corpo do loop para uma função auxiliar ou feche explicitamente.
4. **Slice compartilhando backing array após `append`:** `sub := s[:2]` seguido de `append(sub, x)` sobrescreve o elemento `s[2]` silenciosamente. Use *full slice expression* `s[:2:2]` ou `slices.Clone(s)` quando precisar de isolamento.
5. **`time.After` dentro de loop `select`:** Antes do Go 1.23, `time.After(d)` em loop criava um timer não coletado pelo GC até expirar. Prefira `time.NewTimer` com `defer timer.Stop()` e `Reset` controlado.
6. **`http.Server` sem `ReadHeaderTimeout`:** Vulnerável a ataques Slowloris que prendem conexões indefinidamente enviando headers byte a byte. Sempre configure `ReadHeaderTimeout: 5 * time.Second`.

## Métricas de Sucesso
- `go test -race ./...` e `go vet ./...` 100% verdes
- 0 goroutine leaks sob carga sustentada (`pprof`)

## Referências
- [Effective Go](https://go.dev/doc/effective_go)
- [Google Go Style Guide](https://google.github.io/styleguide/go/)
