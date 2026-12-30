# Layout, Grid Systems & Responsive Design Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar layouts responsivos robustos usando **CSS Grid**, **Flexbox**, **Container Queries (`@container`)**, escala de espaçamento de **4px/8px**, *Bento Grids* e arquitetura *Mobile-First* que se adapta sem quebras de `320px` até monitores ultrawide.

## Inputs
- Wireframes, hierarquia de conteúdo e breakpoints alvo (mobile, tablet, desktop, ultrawide)

## Outputs
- Sistema de grid e escala de espaçamento padronizada
- Componentes responsivos orientados a container (`@container`) e área de toque acessível (`>= 44x44px`)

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

## Métricas de Sucesso
- 0 overflows horizontais em `320px`, `375px`, `768px`, `1280px`, `1920px`
- 100% dos controles interativos mobile com alvo >= `44×44px`

## Referências
- [MDN CSS Container Queries](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_containment/Container_queries)
- [Every Layout — Algorithmic CSS Design](https://every-layout.dev/)
