# TypeScript, Node.js & React Senior Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Métricas de Sucesso
- `tsc --noEmit` com 0 erros em modo `strict`
- 0 ocorrências de `any` em código de produção

## Referências
- [TypeScript Handbook](https://www.typescriptlang.org/docs/handbook/)
- [React Docs — You Might Not Need an Effect](https://react.dev/learn/you-might-not-need-an-effect)
