# Typography & Font Systems Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Checklist Completo de Implementação e Auditoria

### Fase 1: Arquitetura & Escala Tipográfica
- [ ] Definir no máximo 2 famílias de fonte (+ 1 monoespaçada) documentadas em CSS Custom Properties (`--font-display`, `--font-sans`, `--font-mono`).
- [ ] Construir escala modular fluida com `clamp()` respeitando razão harmônica (`1.200` para UI/SaaS ou `1.250` para marketing) de `--text-xs` até `--text-5xl`.
- [ ] Garantir `font-size` base mínimo de `16px` (`1rem`) em `html`/`body` para evitar zoom automático em inputs no iOS Safari e manter legibilidade.
- [ ] Configurar `max-width: 65ch` (faixa `60–75ch`) em blocos de leitura longa, artigos e documentação.

### Fase 2: Refinamento Óptico & Hierarquia
- [ ] Aplicar `line-height` proporcional ao tamanho: `1.05–1.20` em headings grandes (`H1–H2`), `1.25–1.35` em subtítulos (`H3–H4`) e `1.5–1.65` em corpo de texto.
- [ ] Aplicar `letter-spacing` negativo (`-0.02em` a `-0.035em`) em títulos `>= 32px` e positivo (`+0.04em` a `+0.08em`) em labels `UPPERCASE` pequenos (`11–12px`).
- [ ] Habilitar `font-variant-numeric: tabular-nums` em KPIs, tabelas financeiras, timers e gráficos para evitar jitter horizontal.
- [ ] Usar `text-wrap: balance` em headings curtos e `text-wrap: pretty` em parágrafos para eliminar linhas órfãs.

### Fase 3: Performance, Carregamento & Acessibilidade
- [ ] Servir fontes em formato `woff2` (preferencialmente *Variable Fonts* para substituir múltiplos pesos estáticos) com subsetting (`latin`, `latin-ext`) e `unicode-range`.
- [ ] Configurar `font-display: swap` (ou `optional` para corpo em redes lentas) e `@font-face` de fallback ajustado com `size-adjust`, `ascent-override` e `descent-override`.
- [ ] Fazer `preload` apenas da fonte crítica *above-the-fold* (`<link rel="preload" as="font" type="font/woff2" crossorigin>`).
- [ ] Validar que o layout não quebra quando o usuário altera o tamanho de fonte do navegador para `200%` (usar `rem`/`em` em vez de `px` fixo).

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Fontes pesadas, CLS alto e hierarquia quebrada)
```css
/* Carrega 6 arquivos separados sem fallback métrico e usa px fixo */
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600;700;800&family=Open+Sans:wght@400;600;700&display=swap');

body {
  font-family: 'Open Sans', sans-serif;
  font-size: 13px; /* Pequeno demais e trava acessibilidade */
  line-height: 1.2; /* Sufoca parágrafos */
}

h1 {
  font-family: 'Montserrat', sans-serif;
  font-size: 56px; /* Estoura em mobile 360px */
  line-height: 1.5; /* Linhas muito separadas em título grande */
}

.price {
  /* Números mudam de largura ao atualizar em tempo real */
  font-family: 'Open Sans', sans-serif;
}
```

### ✅ Sênior (Variable Font, Fallback Métrico, Escala Fluida e Tabular Nums)
```css
@font-face {
  font-family: "Inter Variable";
  src: url("/fonts/inter-var-latin.woff2") format("woff2");
  font-weight: 100 900;
  font-display: swap;
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+2000-206F;
}

@font-face {
  font-family: "Inter Fallback";
  src: local("Arial");
  size-adjust: 107%;
  ascent-override: 90%;
  descent-override: 22%;
  line-gap-override: 0%;
}

:root {
  --font-sans: "Inter Variable", "Inter Fallback", system-ui, sans-serif;
  --text-base: clamp(1rem, 0.96rem + 0.2vw, 1.0625rem);
  --text-hero: clamp(2rem, 1.4rem + 2.8vw, 3.75rem);
}

body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  line-height: 1.6;
}

h1 {
  font-size: var(--text-hero);
  line-height: 1.1;
  letter-spacing: -0.03em;
  text-wrap: balance;
}

.price {
  font-variant-numeric: tabular-nums lining-nums;
}
```

## Casos Reais e Cenários de Produção

### Cenário 1: Queda de Conversão por CLS `0.24` no Hero da Landing Page
- **Sintoma:** No Chrome User Experience Report (CrUX), a página principal apresentava CLS `0.24` (reprovado no Core Web Vitals) em conexões 4G móveis, com o botão CTA "pulando" 40px para baixo 800ms após o primeiro paint.
- **Causa Raiz:** A fonte display (`Plus Jakarta Sans`) era carregada via `<link>` do Google Fonts sem `preconnect`, sem subsetting e usando `Arial` como fallback sem `size-adjust`. Como a largura média dos glifos da fonte customizada era ~9% maior que Arial, o `H1` quebrava de 2 para 3 linhas no momento do swap.
- **Resolução:** Self-hosting do arquivo `woff2` subsetado (`latin` + `latin-ext`, reduzido de 148KB para 28KB), `<link rel="preload" as="font" crossorigin>` no `<head>`, e declaração de `@font-face` fallback com `size-adjust: 108.5%` e `ascent-override: 92%`. O CLS caiu de `0.24` para `0.01`.

### Cenário 2: Dashboard Financeiro "Tremendo" em Atualizações WebSocket
- **Sintoma:** Em um painel de cotações e métricas de faturamento atualizado a cada 500ms via WebSocket, as colunas de valores e porcentagens vibravam horizontalmente, dificultando a leitura e causando fadiga visual.
- **Causa Raiz:** A fonte proporcional padrão (`Inter`) usa dígitos proporcionais (`1` mais estreito que `8`), alterando a largura do texto a cada tick de número e disparando micro-reflows na célula da tabela.
- **Resolução:** Aplicação de `font-variant-numeric: tabular-nums` + `font-feature-settings: "tnum" 1` na classe `.metric-value` e largura fixa mínima (`min-width: 8ch`) nas colunas numéricas alinhadas à direita (`text-align: right`).

## Edge Cases e Armadilhas Críticas

1. **Zoom automático no iOS Safari em `<input>`:** Qualquer `<input>`, `<select>` ou `<textarea>` com `font-size < 16px` dispara zoom automático indesejado no Safari iOS ao focar. **Solução:** Manter `font-size: max(1rem, 16px)` nos campos de formulário em mobile.
2. **Faux Bold / Faux Italic:** Quando você define `font-weight: 700` mas só carregou o arquivo `400`, o navegador sintetiza um negrito artificial borrado e desproporcional. **Solução:** Usar *Variable Font* com range `font-weight: 100 900` ou carregar explicitamente todos os pesos usados + `font-synthesis: none` em ambientes de auditoria.
3. **Acentos e Caracteres PT-BR Faltando (Fallback Misto):** Subsetting apenas `U+0000-007F` (ASCII) faz letras como `ç`, `ã`, `é`, `ô` renderizarem na fonte do sistema, criando efeito "nota de resgate". **Solução:** Sempre incluir `latin` + `latin-ext` (ou `U+0000-00FF` completo) ao gerar subsets para português.
4. **Overflow de Palavras Longas e URLs em Mobile:** Títulos fluidos com palavras longas (ex.: termos técnicos ou alemão/português) ou hashes/URLs estouram containers estreitos. **Solução:** Combinar `overflow-wrap: anywhere` (ou `hyphens: auto` com `lang="pt-BR"`) em containers de texto dinâmico.
5. **Preload Sem `crossorigin` Causa Download Duplicado:** Fontes são sempre buscadas em modo CORS; omitir `crossorigin` no `<link rel="preload" as="font">` faz o navegador baixar o mesmo `.woff2` duas vezes. **Solução:** Sempre incluir `crossorigin` mesmo para fontes self-hosted no mesmo domínio.
6. **`clamp()` Quebrando Zoom do Usuário (WCAG 1.4.4):** Usar apenas `vw` no argumento preferido (ex.: `clamp(1rem, 4vw, 3rem)`) impede o texto de crescer quando o usuário dá zoom de 200%. **Solução:** Sempre somar uma unidade relativa `rem` ao termo `vw` (ex.: `clamp(1rem, 0.75rem + 1.5vw, 2.5rem)`).

## Métricas de Sucesso
- CLS (Cumulative Layout Shift) < `0.05` no carregamento de fontes
- 100% dos textos respeitando escala de tokens sem `font-size` arbitrário inline

## Referências
- [Utopia — Fluid Type Scale Calculator](https://utopia.fyi/)
- [Practical Typography — Matthew Butterick](https://practicaltypography.com/)
