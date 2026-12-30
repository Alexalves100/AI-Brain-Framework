# Layout, Grid Systems & Responsive Design Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar layouts responsivos robustos usando **CSS Grid**, **Flexbox**, **Container Queries (`@container`)**, escala de espaçamento de **4px/8px**, *Bento Grids* e arquitetura *Mobile-First* que se adapta sem quebras de `320px` até monitores ultrawide.

## Inputs
- Wireframes, hierarquia de conteúdo e breakpoints alvo (mobile, tablet, desktop, ultrawide)

## Outputs
- Sistema de grid e escala de espaçamento padronizada
- Componentes responsivos orientados a container (`@container`) e área de toque acessível (`>= 44x44px`)

## Matriz de Breakpoints Multi-Tela (Todos os Dispositivos)

| Faixa | Dispositivos Alvo | Colunas / Layout | Cuidados Específicos |
| :--- | :--- | :--- | :--- |
| **`280px–359px`** | Foldables fechados, smartwatches/mini | 1 coluna | Sem padding excessivo (`12px`), zero overflow horizontal, texto fluido |
| **`360px–479px`** | Smartphones (portrait) | 1 coluna | Bottom nav / drawer, touch targets `>= 44×44px`, usar `100dvh` em vez de `100vh`, `env(safe-area-inset-*)` |
| **`480px–639px`** | Smartphones grandes / landscape | 1–2 colunas | Atenção à altura curta em landscape (evitar headers fixos altos) |
| **`640px–1023px`** | Tablets (portrait/landscape) | 2–8 colunas | Sidebar colapsável, Container Queries (`@container`) nos cards |
| **`1024px–1439px`** | Notebooks / Desktops | 12 colunas | Sidebar fixa + área principal, hover states completos |
| **`1440px–1919px`** | Monitores Full HD | 12 colunas (`max-width: 1440px`) | Limitar largura de texto (`60ch–72ch`) para conforto visual |
| **`>= 1920px`** | Ultrawide, 2K, 4K e TVs | Container centralizado (`max-width: 1600px`) | Evitar esticar tabelas/textos ponta a ponta; aumentar escala tipográfica em TV (`10-foot UI`) |

## Regras de Layout & Espaçamento
- **Escala Base 4px/8px:** Todos os paddings, margins e gaps devem ser múltiplos de `4px` (`4, 8, 12, 16, 24, 32, 48, 64`).
- **Grid para 2D, Flexbox para 1D:** Usar CSS Grid para macro-layout e cards alinhados; Flexbox para barras de navegação, botões e alinhamento linear.
- **Container Queries sobre Media Queries em Componentes:** Componentes reutilizáveis (ex.: Card em sidebar vs área principal) devem reagir ao tamanho do **seu container**, não apenas da viewport.
- **Alvos de Toque (Touch Targets):** Botões e links em mobile devem ter área clicável mínima de `44×44px` (WCAG 2.5.5).

## Invariantes
- **Zero Overflow Horizontal:** Nenhuma viewport entre `320px` e `1920px` pode gerar scrollbar horizontal acidental.
- **Mobile-First:** Estilos base devem atender mobile; regras `@media (min-width: ...)` expandem progressivamente o layout.
- **Z-Index Gerenciado por Tokens:** Proibido usar `z-index: 99999`; usar escala fixa (`--z-dropdown: 100`, `--z-sticky: 200`, `--z-modal: 400`, `--z-toast: 500`).

## Interfaces
- `26-ui-design-skill.md` & `71-typography-fonts-skill.md` & `74-motion-microinteractions-skill.md`

## Quando Usar
- Ao estruturar páginas, dashboards, formulários e bibliotecas de componentes responsivos

## Quando NÃO Usar
- Em serviços backend sem camada de apresentação

## Anti-Patterns
- ❌ Usar `width: 1200px` fixo em vez de `max-width: 1200px; width: 100%`
- ❌ Usar `z-index: 999999` para tentar corrigir stacking context quebrado
- ❌ Espaçamentos arbitrários (`13px`, `27px`, `35px`) fora da escala 4/8px

## Exemplos

### Exemplo 1: Grid Auto-Responsivo + Container Query
```css
.bento-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: 1.5rem;
}

.card-wrapper {
  container-type: inline-size;
}

@container (min-width: 420px) {
  .card {
    display: grid;
    grid-template-columns: 120px 1fr;
    gap: 1rem;
  }
}
```

## Checklist Completo de Implementação e Auditoria

### Fase 1: Macro-Layout & Mobile-First
- [ ] Estruturar CSS em abordagem *Mobile-First* (regras base para `320px–479px`, expandindo via `@media (min-width: ...)`).
- [ ] Definir escala de espaçamento estrita de `4px/8px` via tokens (`--space-1: 0.25rem` até `--space-16: 4rem`).
- [ ] Usar `100dvh` (com fallback `100vh`) em vez de `100vh` puro em telas full-height mobile para não cortar conteúdo sob a barra de endereço.
- [ ] Aplicar `env(safe-area-inset-top/bottom/left/right)` em headers fixos, bottom navs e modais para dispositivos com notch/Dynamic Island.

### Fase 2: Grid, Flexbox & Container Queries
- [ ] Usar CSS Grid para layouts bidimensionais (páginas, dashboards, Bento Grids) e Flexbox para alinhamentos unidimensionais (navbars, grupos de botões).
- [ ] Aplicar `minmax(min(100%, 280px), 1fr)` em grids auto-responsivos para evitar overflow em viewports menores que o mínimo da coluna.
- [ ] Usar `@container` (`container-type: inline-size`) em componentes reutilizáveis (cards, widgets, filtros) para que se adaptem ao container pai, não apenas à viewport.
- [ ] Limitar containers principais em telas ultrawide (`max-width: 1440px` ou `1600px; margin-inline: auto`) e blocos de texto (`max-width: 68ch`).

### Fase 3: Interação, Stacking & Auditoria Multi-Viewport
- [ ] Garantir alvos de toque mínimos de `44×44px` em botões, links de menu, checkboxes e ícones clicáveis no mobile (WCAG 2.5.5).
- [ ] Gerenciar todas as camadas via tokens de `z-index` (`--z-dropdown`, `--z-sticky`, `--z-modal`, `--z-toast`) e `isolation: isolate` em componentes complexos.
- [ ] Garantir que tabelas largas em mobile tenham wrapper com `overflow-x: auto` (ou modo card empilhado) sem causar scroll horizontal na `<body>`.
- [ ] Auditar visualmente em 5 viewports obrigatórias: `320px`, `375px`, `768px`, `1280px` e `1920px` confirmando `document.documentElement.scrollWidth <= window.innerWidth`.

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Larguras fixas, `100vh` quebrado no iOS e `z-index` caótico)
```css
.page-shell {
  width: 1200px; /* Gera scroll horizontal em qualquer tela < 1200px */
  height: 100vh; /* Barra do Safari iOS corta o rodapé */
  display: flex;
}

.cards {
  display: grid;
  grid-template-columns: repeat(4, 300px); /* Estoura em tablet e mobile */
  gap: 17px; /* Fora da escala 4/8px */
}

.dropdown-menu {
  z-index: 999999; /* Guerra de z-index */
}
```

### ✅ Sênior (Fluido, Safe-Area, Container Queries e Tokens de Z-Index)
```css
:root {
  --space-4: 1rem;
  --space-6: 1.5rem;
  --z-sticky: 200;
  --z-dropdown: 300;
  --z-modal: 400;
}

.page-shell {
  width: 100%;
  max-width: 90rem; /* 1440px */
  margin-inline: auto;
  min-height: 100vh;
  min-height: 100dvh;
  padding-inline: clamp(1rem, 3vw, 2rem);
  padding-bottom: max(var(--space-6), env(safe-area-inset-bottom));
}

.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: var(--space-6);
}

.card-slot {
  container-type: inline-size;
}

.dropdown-menu {
  position: absolute;
  z-index: var(--z-dropdown);
}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Botão de Checkout Cortado no Safari iOS (Bug do `100vh`)
- **Sintoma:** Usuários de iPhone reportavam que o botão fixo "Finalizar Pedido" no rodapé de um drawer full-screen ficava parcialmente oculto atrás da barra de navegação do Safari, derrubando a conversão mobile em 18%.
- **Causa Raiz:** O drawer usava `height: 100vh`, que no Safari iOS calcula a altura considerando a barra de endereço recolhida, empurrando os últimos ~70px para fora da área visível inicial, além de não considerar o `safe-area-inset-bottom` (home indicator).
- **Resolução:** Substituição de `height: 100vh` por `height: 100dvh` (Dynamic Viewport Height) e adição de `padding-bottom: calc(1rem + env(safe-area-inset-bottom))` no footer do drawer.

### Cenário 2: Card Quebrado Quando Reutilizado na Sidebar
- **Sintoma:** Um componente `<ProductCard />` estilizado com `@media (min-width: 1024px)` exibia layout horizontal de 2 colunas perfeitamente na área principal, mas ficava esmagado e ilegível quando inserido na sidebar de `300px` em telas desktop (`1440px`).
- **Causa Raiz:** Media Queries consultam a largura da **viewport inteira** (`1440px`), ignorando que o container onde o card estava montado tinha apenas `300px`.
- **Resolução:** Adição de `container-type: inline-size` no wrapper do card e substituição da `@media (min-width: 1024px)` por `@container (min-width: 420px)`. O mesmo componente passou a renderizar empilhado na sidebar e horizontal na área principal automaticamente.

## Edge Cases e Armadilhas Críticas

1. **Filho de Grid/Flex Estourando o Container (`min-width: auto`):** Por padrão, itens dentro de CSS Grid ou Flexbox têm `min-width: auto`, impedindo que encolham abaixo do tamanho de um `<pre>`, URL longa ou tabela interna, gerando overflow horizontal. **Solução:** Aplicar `min-width: 0` nos filhos de Grid/Flex que contêm conteúdo truncável ou rolável.
2. **`overflow: hidden` Quebrando `position: sticky`:** Se qualquer ancestral de um elemento `position: sticky` tiver `overflow: hidden`, `auto` ou `scroll`, o sticky deixa de funcionar silenciosamente. **Solução:** Usar `overflow-x: clip` em vez de `overflow-x: hidden` nos containers ancestrais.
3. **Scroll Horizontal Causado por `100vw` no Windows:** No Windows, a scrollbar vertical clássica ocupa ~15px; usar `width: 100vw` inclui a largura da scrollbar e cria uma scrollbar horizontal indesejada. **Solução:** Usar `width: 100%` em vez de `100vw`.
4. **Layout Shift ao Abrir/Fechar Modais (Desaparecimento da Scrollbar):** Travar o scroll do `body` ao abrir um modal remove a scrollbar vertical e desloca toda a página 15px para a direita. **Solução:** Aplicar `scrollbar-gutter: stable` no `html` para reservar o espaço da scrollbar de forma consistente.
5. **Stacking Context Acidental:** Propriedades como `transform`, `opacity < 1`, `filter` ou `backdrop-filter` criam um novo *stacking context*, prendendo dropdowns/tooltips internos abaixo de elementos irmãos mesmo com `z-index: 9999`. **Solução:** Renderizar overlays/popovers via Portal no topo do DOM (ou usar a *Top Layer* nativa com `<dialog>` / Popover API).
6. **Orientação Landscape em Smartphones:** Em `667×375px` (iPhone deitado), um header fixo de `80px` + banner de cookies ocupa quase metade da altura útil. **Solução:** Usar `@media (max-height: 500px)` para compactar headers fixos ou torná-los estáticos em telas de baixa altura.

## Métricas de Sucesso
- 0 overflows horizontais em `320px`, `375px`, `768px`, `1280px`, `1920px`
- 100% dos controles interativos mobile com alvo >= `44×44px`

## Referências
- [MDN CSS Container Queries](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_containment/Container_queries)
- [Every Layout — Algorithmic CSS Design](https://every-layout.dev/)
