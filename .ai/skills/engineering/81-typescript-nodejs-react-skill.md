# TypeScript, Node.js & React Senior Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Escrever código **TypeScript** estritamente tipado (`strict: true`), backends **Node.js** resilientes e interfaces **React / Next.js** performáticas, eliminando `any`, validando dados externos em runtime (**Zod**), prevenindo vazamentos de memória e garantindo renderização limpa.

## Inputs
- Código `.ts`/`.tsx`, `tsconfig.json`, `package.json` e requisitos de API/UI

## Outputs
- Código TypeScript strict com *discriminated unions*, validação em runtime nas bordas e hooks React sem re-renders desnecessários

## Padrões Sênior
- **TypeScript Strict:** Ativar `strict: true`, `noUncheckedIndexedAccess: true` e `exactOptionalPropertyTypes: true`; usar `unknown` (nunca `any`) para dados externos e estreitar com **Zod**.
- **Discriminated Unions:** Modelar estados assíncronos como `{ status: "idle" | "loading" } | { status: "success"; data: T } | { status: "error"; error: string }` em vez de múltiplos booleans inconsistentes.
- **Node.js Event Loop:** Nunca bloquear o event loop com operações síncronas (`fs.readFileSync`, `crypto.pbkdf2Sync`, regex catastróficas); usar `AbortController` para timeouts.
- **React Limpo:** Derivar estado durante o render em vez de `useEffect` desnecessário; usar chaves estáveis (nunca índice de array em listas mutáveis).

## Invariantes
- **Zero `any` Implícito ou Explícito:** Todo dado vindo de rede/JSON deve ser validado na borda (Zod/Valibot).
- **AbortSignal em Fetch:** Toda requisição HTTP assíncrona deve suportar cancelamento e timeout.

## Interfaces
- `26-ui-design-skill.md` & `71-typography-fonts-skill.md` & `61-owasp-api-security-skill.md`

## Quando Usar
- Em projetos frontend React/Next.js/Vue e backends Node.js/TypeScript

## Quando NÃO Usar
- Em serviços puramente Python/Go/Rust

## Anti-Patterns
- ❌ `as any` ou `@ts-ignore` para calar o compilador
- ❌ `useEffect` para sincronizar estado derivado que poderia ser calculado diretamente no render
- ❌ Promises flutuantes sem `await` ou `.catch()` (*UnhandledPromiseRejection*)

## Exemplos

### Exemplo 1: Validação na Borda com Zod + Discriminated Union
```ts
import { z } from "zod";

const CreateOrderSchema = z.object({
  tenantId: z.string().uuid(),
  amountCents: z.number().int().positive(),
});

export type CreateOrderInput = z.infer<typeof CreateOrderSchema>;

export function parseOrder(raw: unknown): CreateOrderInput {
  return CreateOrderSchema.parse(raw);
}
```

## Checklist Completo de Implementação e Auditoria

### TypeScript Strict & Segurança de Tipos
- [ ] Habilitar no `tsconfig.json`: `strict: true`, `noUncheckedIndexedAccess: true`, `exactOptionalPropertyTypes: true`, `noImplicitReturns: true`.
- [ ] Eliminar 100% de `any`, `as unknown as T` injustificados e `@ts-ignore` (usar `@ts-expect-error` com justificativa apenas em testes de tipo).
- [ ] Validar 100% das bordas externas (body HTTP, query params, env vars, respostas de APIs externas) com **Zod** ou **Valibot**.
- [ ] Modelar estados mutuamente exclusivos com *Discriminated Unions* e checar exaustividade com `never` (`assertNever`).

### Node.js Runtime & Event Loop
- [ ] Garantir zero chamadas síncronas bloqueantes (`fs.readFileSync`, `execSync`, `crypto.scryptSync`) em rotas HTTP ou workers.
- [ ] Passar `AbortSignal.timeout(ms)` (ou `AbortController`) em todas as chamadas `fetch` e operações assíncronas externas.
- [ ] Garantir que toda Promise seja aguardada (`await`) ou tratada (ativar regra ESLint `@typescript-eslint/no-floating-promises`).
- [ ] Tratar `SIGTERM`/`SIGINT` fechando servidor HTTP e pools de banco com *graceful shutdown*.

### React & Performance de Renderização
- [ ] Remover `useEffect` desnecessários usados apenas para derivar estado ou transformar props (calcular diretamente no render).
- [ ] Limpar *subscriptions*, timers e `AbortController` na função de *cleanup* de todo `useEffect` que faz I/O.
- [ ] Usar chaves (`key`) estáveis e únicas baseadas em ID de domínio — nunca índice de array em listas reordenáveis/filtráveis.
- [ ] Isolar estado local próximo de onde é usado para evitar re-renders em cascata na árvore inteira.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (`any`, Booleans Inconsistentes, `useEffect` Sem Cancelamento)
```tsx
function UserProfile({ userId }: { userId: any }) {
  const [user, setUser] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    // Sem AbortController -> race condition se userId mudar rápido!
    // Sem validação runtime -> crash silencioso se API mudar contrato
    fetch(`/api/users/${userId}`)
      .then((r) => r.json())
      .then((data) => { setUser(data); setLoading(false); })
      .catch((e) => { setError(e.message); setLoading(false); });
  }, [userId]);

  if (loading) return <p>Carregando...</p>;
  return <div>{user?.name}</div>;
}
```

### ✅ Sênior (Discriminated Union, Zod na Borda e `AbortController`)
```tsx
import { useEffect, useState } from "react";
import { z } from "zod";

const UserSchema = z.object({ id: z.string().uuid(), name: z.string().min(1) });
type User = z.infer<typeof UserSchema>;

type AsyncState<T> =
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "error"; message: string };

export function UserProfile({ userId }: { userId: string }) {
  const [state, setState] = useState<AsyncState<User>>({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading" });

    (async () => {
      try {
        const res = await fetch(`/api/users/${encodeURIComponent(userId)}`, {
          signal: controller.signal,
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const parsed = UserSchema.parse(await res.json());
        setState({ status: "success", data: parsed });
      } catch (err) {
        if (controller.signal.aborted) return;
        setState({ status: "error", message: err instanceof Error ? err.message : "Erro inesperado" });
      }
    })();

    return () => controller.abort();
  }, [userId]);

  if (state.status === "loading") return <p>Carregando...</p>;
  if (state.status === "error") return <p role="alert">{state.message}</p>;
  return <div>{state.data.name}</div>;
}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Travamento do Event Loop Node.js por Regex Catastrófica (ReDoS)
- **Sintoma:** O servidor BFF em Node.js congelava por 12 segundos sob requisições específicas de busca, derrubando os *liveness probes* do Kubernetes.
- **Causa Raiz:** Uma regex com quantificadores aninhados (`(a+)+$`) rodava de forma síncrona na thread única do event loop sobre input de usuário não limitado.
- **Resolução:** Substituir a regex por validação linear com `z.string().max(200)` + parser simples sem backtracking, adicionar `re2` quando regex complexa for inevitável e monitorar *Event Loop Lag* via `perf_hooks.monitorEventLoopDelay`.

### Cenário 2: Race Condition em Busca Autocomplete no React
- **Sintoma:** Ao digitar "Brasil" rapidamente, a tela exibia os resultados de "Bra" sobrescrevendo os de "Brasil".
- **Causa Raiz:** A resposta da requisição mais antiga ("Bra") chegou depois da mais recente ("Brasil"), e o `useEffect` não cancelava nem ignorava respostas obsoletas.
- **Resolução:** Cancelar a requisição anterior via `AbortController` no cleanup do `useEffect` (ou adotar TanStack Query, que gerencia cancelamento, cache e deduplicação automaticamente).

## Edge Cases e Armadilhas Críticas
1. **`noUncheckedIndexedAccess` desativado:** Em TypeScript padrão, `const x = arr[0]` tem tipo `T` em vez de `T | undefined`, escondendo `TypeError: Cannot read properties of undefined` em runtime. Sempre ative `noUncheckedIndexedAccess: true`.
2. **`JSON.parse` retorna `any`:** O tipo de retorno de `JSON.parse()` na stdlib é `any`, que contamina silenciosamente o código tipado. Sempre envolva em função que retorna `unknown` e valide com Zod.
3. **Closure obsoleta (*Stale Closure*) em React Hooks:** Capturar `count` dentro de `setInterval` com deps `[]` lê sempre o valor inicial. Use atualização funcional `setCount((prev) => prev + 1)` ou `useRef` para valores mutáveis fora do render.
4. **Igualdade referencial quebrando `useMemo` / `useEffect`:** Passar objetos/arrays literais inline (`options={{ limit: 10 }}`) cria nova referência a cada render, disparando efeitos em loop infinito. Estabilize com primitivos nas dependências ou `useMemo`.
5. **Memory Leak por EventEmitter sem `removeListener`:** Registrar listeners em objetos de longa duração (WebSockets, `process.on`, `window.addEventListener`) sem removê-los no teardown vaza memória continuamente em SPAs e servidores Node.
6. **`Promise.all` falha rápido deixando promises órfãs:** Se uma promise rejeita em `Promise.all`, as outras continuam executando em background; use `Promise.allSettled` quando precisar coletar todos os resultados/erros ou passe um `AbortController` compartilhado.

## Métricas de Sucesso
- `tsc --noEmit` com 0 erros em modo `strict`
- 0 ocorrências de `any` em código de produção

## Referências
- [TypeScript Handbook](https://www.typescriptlang.org/docs/handbook/)
- [React Docs — You Might Not Need an Effect](https://react.dev/learn/you-might-not-need-an-effect)
