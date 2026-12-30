# Motion Design & Micro-Interactions Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar animações funcionais e micro-interações fluidas a **60fps** que reforçam feedback de estado, continuidade espacial e percepção de velocidade, respeitando rigorosamente acessibilidade (`prefers-reduced-motion`) e orçamento de performance do navegador.

## Inputs
- Fluxos de interação (hover, focus, modais, drawers, toasts, transições de estado, loading skeletons)

## Outputs
- Tokens de duração e curvas de easing padronizados
- Animações GPU-composited (`transform`, `opacity`) sem *layout thrashing*

## Tokens de Tempo e Easing

| Tipo de Interação | Duração | Curva de Easing |
| :--- | :--- | :--- |
| **Micro-feedback** (hover, toggle, checkbox) | `120ms–180ms` | `cubic-bezier(0.2, 0, 0, 1)` |
| **Entrada de elemento** (modal, popover, toast) | `200ms–280ms` | `cubic-bezier(0.16, 1, 0.3, 1)` (ease-out) |
| **Saída de elemento** (fechar modal/drawer) | `150ms–200ms` | `cubic-bezier(0.4, 0, 1, 1)` (ease-in) |
| **Skeleton / Loading** | `1200ms–1600ms` | `ease-in-out` sutil |

## Invariantes
- **Apenas Propriedades Composited:** Animar somente `transform` e `opacity` (nunca `top`, `left`, `width`, `height` ou `margin`).
- **Respeito a `prefers-reduced-motion`:** Toda animação não-essencial deve ser reduzida ou substituída por cross-fade instantâneo quando o usuário ativar redução de movimento no SO.
- **Propósito Funcional:** Toda animação deve comunicar estado, hierarquia ou feedback; nunca atrasar ações frequentes do usuário.

## Interfaces
- `26-ui-design-skill.md` & `73-layout-grid-responsive-skill.md`

## Quando Usar
- Ao construir componentes interativos, transições de estado, skeletons e feedback visual

## Quando NÃO Usar
- Em interfaces estáticas ou e-mails HTML

## Anti-Patterns
- ❌ Animações de entrada lentas (`> 500ms`) bloqueando cliques em ações cotidianas
- ❌ Animar `height: auto` ou `box-shadow` pesado em listas longas (queda para < 30fps)
- ❌ Ignorar `@media (prefers-reduced-motion: reduce)`

## Exemplos

### Exemplo 1: Transição Composited com Suporte a Reduced Motion
```css
:root {
  --ease-out-expo: cubic-bezier(0.16, 1, 0.3, 1);
  --dur-fast: 150ms;
  --dur-base: 240ms;
}

.modal-panel {
  transition: transform var(--dur-base) var(--ease-out-expo),
              opacity var(--dur-base) var(--ease-out-expo);
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

## Métricas de Sucesso
- 60fps estáveis (frame time < `16.6ms`) sem *layout recalculations* durante animações
- 100% de conformidade com `prefers-reduced-motion`

## Referências
- [Web.dev — High-Performance CSS Animations](https://web.dev/articles/animations-guide)
- [Material Design 3 — Motion Guidelines](https://m3.material.io/styles/motion/overview)
