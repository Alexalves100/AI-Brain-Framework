# Motion Design & Micro-Interactions Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Fase 1: Tokens & Coreografia Funcional
- [ ] Padronizar durações em tokens (`--dur-instant: 100ms`, `--dur-fast: 150ms`, `--dur-base: 240ms`, `--dur-slow: 360ms`) e curvas (`--ease-out-expo`, `--ease-in-out`).
- [ ] Garantir assimetria temporal: entradas (`ease-out`, `200–280ms`) ligeiramente mais longas que saídas (`ease-in`, `150–200ms`) para sensação de agilidade.
- [ ] Limitar animações de UI cotidianas a `<= 300ms` para nunca atrasar usuários recorrentes (*power users*).
- [ ] Usar *stagger* curto (`30–50ms` por item, teto total de `300ms`) em listas, evitando atrasos perceptíveis em listas longas.

### Fase 2: Performance GPU & 60fps
- [ ] Animar estritamente propriedades *composited* (`transform`, `opacity`, `clip-path` simples) — nunca `top`, `left`, `width`, `height`, `padding` ou `margin`.
- [ ] Evitar `will-change: transform` permanente em dezenas de elementos (estoura memória de VRAM); aplicar apenas sob demanda ou em camadas críticas.
- [ ] Garantir que animações sejam **interrompíveis** (preferir CSS `transition` ou animações baseadas em física/spring sobre `@keyframes` bloqueantes).
- [ ] Auditar no Chrome DevTools (Performance + Rendering → Paint Flashing / Layout Shift Regions) garantindo frame time `< 16.6ms` em CPU throttled `4x`.

### Fase 3: Acessibilidade & Feedback de Estado
- [ ] Implementar `@media (prefers-reduced-motion: reduce)` removendo deslocamentos espaciais (slides/zooms/parallax) e mantendo apenas cross-fades curtos ou trocas instantâneas.
- [ ] Evitar conteúdo piscando mais de 3 vezes por segundo (WCAG 2.3.1 — prevenção de convulsões fotossensíveis).
- [ ] Sincronizar skeletons de carregamento com o layout real do conteúdo para evitar salto brusco (*CLS*) quando os dados chegam.
- [ ] Garantir que elementos saindo da tela (`opacity: 0`) recebam `pointer-events: none` / `inert` ou sejam desmontados ao fim da transição para não interceptar cliques nem foco de teclado.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Layout thrashing, `height` animado e sem `prefers-reduced-motion`)
```css
/* Dispara Layout + Paint a cada frame (cai para ~20fps em mobile) */
.drawer {
  position: fixed;
  right: -360px;
  width: 360px;
  transition: right 0.6s linear, box-shadow 0.6s linear; /* Lento, robótico e caro */
}

.drawer.open {
  right: 0;
  box-shadow: 0 25px 60px rgba(0, 0, 0, 0.45);
}

.accordion-content {
  max-height: 0;
  overflow: hidden;
  transition: max-height 0.5s ease; /* Timing quebrado quando altura real << max-height */
}
```

### ✅ Sênior (GPU Composited, Curvas Naturais, Accordion com Grid e Reduced Motion)
```css
:root {
  --ease-out-expo: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-in-quad: cubic-bezier(0.4, 0, 1, 1);
  --dur-enter: 240ms;
  --dur-exit: 180ms;
}

.drawer {
  position: fixed;
  inset-block: 0;
  right: 0;
  width: min(100vw, 360px);
  transform: translate3d(100%, 0, 0);
  opacity: 0;
  pointer-events: none;
  transition:
    transform var(--dur-exit) var(--ease-in-quad),
    opacity var(--dur-exit) var(--ease-in-quad);
}

.drawer[data-open="true"] {
  transform: translate3d(0, 0, 0);
  opacity: 1;
  pointer-events: auto;
  transition:
    transform var(--dur-enter) var(--ease-out-expo),
    opacity var(--dur-enter) var(--ease-out-expo);
}

/* Accordion suave sem magic numbers de max-height */
.accordion-body {
  display: grid;
  grid-template-rows: 0fr;
  transition: grid-template-rows 220ms var(--ease-out-expo);
}
.accordion-body[data-open="true"] { grid-template-rows: 1fr; }
.accordion-inner { overflow: hidden; }

@media (prefers-reduced-motion: reduce) {
  .drawer {
    transform: none;
    transition: opacity 100ms linear;
  }
  .accordion-body { transition: none; }
}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Travamento (15fps) ao Abrir Sidebar em Laptops Modestos e Android
- **Sintoma:** Ao abrir a sidebar lateral de um SaaS com 200 linhas de tabela visíveis, a animação engasgava visivelmente (~15fps) e o ventilador disparava.
- **Causa Raiz:** A sidebar animava `width: 0px -> 280px` dentro de um layout Flex, forçando o navegador a recalcular o layout (*reflow*) de toda a tabela de 200 linhas em cada um dos 60 frames por segundo.
- **Resolução:** Conversão da sidebar em overlay (ou layout com `transform: translate3d(...)`) deixando a tabela intacta durante a transição. O tempo de frame caiu de `62ms` para `4.2ms` (60fps constantes).

### Cenário 2: Cliques "Fantasmas" em Toast Invisível
- **Sintoma:** Usuários reclamavam que o botão "Salvar" no canto superior direito parava de responder por alguns segundos após uma notificação toast desaparecer.
- **Causa Raiz:** O container do toast animava `opacity: 1 -> 0`, mas continuava no DOM com `pointer-events: auto` e `z-index: 500`, bloqueando invisivelmente todos os cliques atrás dele.
- **Resolução:** Aplicação de `pointer-events: none` no container wrapper dos toasts (habilitando `pointer-events: auto` apenas nos cards individuais ativos) e desmontagem do nó após o evento `transitionend`.

## Edge Cases e Armadilhas Críticas

1. **Abuso de `will-change: transform`:** Aplicar `will-change` em todos os cards de uma lista de 500 itens cria 500 camadas de textura na GPU, podendo travar abas móveis por falta de memória. **Solução:** Usar `will-change` apenas em 1–3 elementos realmente pesados durante a interação ativa e remover após o término.
2. **Animação de Entrada Bloqueando Teclado/Leitores de Tela:** Modais com `opacity: 0` ocultos visualmente mas ainda no DOM sem `visibility: hidden` ou `inert` permitem que o usuário navegue com `Tab` por botões invisíveis. **Solução:** Combinar `opacity: 0` com `visibility: hidden` (ou atributo HTML `inert`) quando fechado.
3. **Efeito "Bounce" / Overshoot em Modais Corporativos:** Curvas `cubic-bezier` com valor Y > `1.0` fazem um modal passar do ponto e voltar, o que funciona em jogos mas passa sensação amadora em dashboards financeiros/médicos. **Solução:** Reservar *overshoot* apenas para micro-ícones lúdicos (ex.: botão de curtir); usar `ease-out` sem rebote em containers estruturais.
4. **Hover "Preso" em Dispositivos Touch:** Em celulares, tocar em um card com `:hover { transform: scale(1.03); }` deixa o card permanentemente ampliado até o usuário tocar em outro lugar. **Solução:** Envolver efeitos de hover em `@media (hover: hover) and (pointer: fine) { ... }`.
5. **Transição Dispara no Carregamento Inicial da Página:** Definir `transition: all 200ms` em elementos que mudam de cor/tema no boot gera flashes e movimentos indesejados ao carregar a página. **Solução:** Nunca usar `transition: all`; listar explicitamente apenas as propriedades animadas (`transition: transform 200ms, opacity 200ms`).
6. **Reduced Motion Não Significa Zero Feedback:** Remover `animation-duration` indiscriminadamente com `!important` pode quebrar spinners de loading (usuário acha que o app travou). **Solução:** Em `prefers-reduced-motion: reduce`, eliminar movimentos espaciais (slides/parallax), mas manter indicadores de estado claros (ex.: opacidade pulsante lenta ou texto `"Carregando..."`).

## Métricas de Sucesso
- 60fps estáveis (frame time < `16.6ms`) sem *layout recalculations* durante animações
- 100% de conformidade com `prefers-reduced-motion`

## Referências
- [Web.dev — High-Performance CSS Animations](https://web.dev/articles/animations-guide)
- [Material Design 3 — Motion Guidelines](https://m3.material.io/styles/motion/overview)
