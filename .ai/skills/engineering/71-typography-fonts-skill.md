# Typography & Font Systems Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Projetar sistemas tipográficos profissionais com hierarquia clara, *font pairing* coerente, escalas tipográficas fluidas (`clamp()`), *variable fonts*, otimização de carregamento (`font-display: swap`, subsetting) e legibilidade garantida em desktop e mobile.

## Inputs
- Identidade visual da marca / produto (editorial, SaaS técnico, fintech, criativo)
- Requisitos de densidade de informação (dashboards, landing pages, documentação)

## Outputs
- Escala tipográfica modular em CSS Custom Properties (`--text-xs` até `--text-5xl`)
- Regras de *font pairing* (Display + Body + Mono), `line-height`, `letter-spacing` e `max-width` de leitura (`60–75ch`)
- Estratégia de carregamento de fontes com zero *FOIT* e mínimo *CLS*

## Diretrizes de Tipografia Sênior

| Elemento | Regra Prática | Valores Recomendados |
| :--- | :--- | :--- |
| **Escala Modular** | Razão harmônica entre níveis | `1.200` (Minor Third — UI/SaaS) ou `1.250` (Major Third — Marketing) |
| **Body Text** | Legibilidade confortável | `16px` (`1rem`) mínimo; `line-height: 1.5–1.65`; largura `60ch–72ch` |
| **Headings (H1–H3)** | Presença e compactação óptica | `line-height: 1.1–1.25`; `letter-spacing: -0.02em` a `-0.03em` |
| **Números em Dashboards** | Alinhamento vertical perfeito | `font-variant-numeric: tabular-nums` |
| **Font Pairing** | Máximo 2 famílias (+ 1 mono) | Ex.: `Plus Jakarta Sans` + `Inter` + `JetBrains Mono` ou `Instrument Serif` + `Geist` |
| **Performance** | Evitar layout shift | `woff2`, `font-display: swap`, `size-adjust` no fallback |

## Invariantes
- **Máximo 2 Famílias de Fonte (+ Mono):** Excesso de fontes degrada performance e quebra consistência visual.
- **Corpo Mínimo 14–16px:** Nunca usar texto de leitura principal abaixo de `14px`.
- **Números Tabulares em Métricas:** KPIs, tabelas financeiras e contadores devem usar `tabular-nums`.
- **Tracking Negativo em Títulos Grandes:** Títulos `>= 32px` devem ter `letter-spacing` levemente negativo (`-0.02em`) para equilíbrio óptico.

## Interfaces
- `26-ui-design-skill.md` & `72-color-theory-tokens-skill.md`
- `framework/standards/css_tokens.py` & `framework/engines/fullstack_ui.py`

## Quando Usar
- Ao criar Design Systems, landing pages, dashboards, apps web ou documentação

## Quando NÃO Usar
- Em APIs backend puras sem interface visual

## Anti-Patterns
- ❌ Usar `line-height: 1.5` em títulos gigantes de `56px` (linhas ficam soltas)
- ❌ Carregar 8 pesos de 4 fontes diferentes do Google Fonts (bloqueia renderização)
- ❌ Parágrafos ocupando `100%` da largura em telas ultrawide (`> 90ch` cansa a leitura)

## Exemplos

### Exemplo 1: Escala Tipográfica Fluida em CSS
```css
:root {
  --font-sans: "Inter", system-ui, -apple-system, sans-serif;
  --font-display: "Plus Jakarta Sans", var(--font-sans);
  --font-mono: "JetBrains Mono", ui-monospace, monospace;

  --text-sm: clamp(0.875rem, 0.84rem + 0.15vw, 0.9375rem);
  --text-base: clamp(1rem, 0.96rem + 0.2vw, 1.0625rem);
  --text-2xl: clamp(1.5rem, 1.25rem + 1.2vw, 2.25rem);
  --text-4xl: clamp(2.25rem, 1.7rem + 2.5vw, 3.75rem);
}

h1 {
  font-family: var(--font-display);
  font-size: var(--text-4xl);
  line-height: 1.1;
  letter-spacing: -0.03em;
  text-wrap: balance;
}

.kpi-value {
  font-variant-numeric: tabular-nums;
}
```

## Métricas de Sucesso
- CLS (Cumulative Layout Shift) < `0.05` no carregamento de fontes
- 100% dos textos respeitando escala de tokens sem `font-size` arbitrário inline

## Referências
- [Utopia — Fluid Type Scale Calculator](https://utopia.fyi/)
- [Practical Typography — Matthew Butterick](https://practicaltypography.com/)
