# Color Theory, Semantic Tokens & Contrast Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Construir sistemas de cores perceptualmente uniformes (**OKLCH** / HSL), arquiteturas de **Design Tokens semânticos** (primitivos → semânticos → componente), suporte nativo a **Light/Dark Mode** e conformidade estrita de contraste (**WCAG 2.1 AA/AAA** e **APCA**), incluindo acessibilidade para daltonismo.

## Inputs
- Cor primária da marca, personalidade do produto e modos suportados (Light/Dark/High-Contrast)
- Requisitos de acessibilidade (WCAG AA mínimo: `4.5:1` texto normal, `3:1` texto grande/UI)

## Outputs
- Paleta completa em escala 50–950 (Brand, Neutral, Success, Warning, Danger, Info)
- Camada de tokens semânticos (`--bg-canvas`, `--bg-surface`, `--text-primary`, `--border-subtle`, `--accent-primary`)
- Regras de elevação em Dark Mode e validação de contraste

## Arquitetura de Tokens em 3 Camadas

| Camada | Exemplo | Função |
| :--- | :--- | :--- |
| **1. Primitivos** | `--blue-600: oklch(0.55 0.22 260)` | Paleta bruta; nunca usada diretamente em componentes |
| **2. Semânticos** | `--surface-card`, `--text-muted`, `--action-primary` | Define **intenção**; troca automaticamente entre Light e Dark Mode |
| **3. Componente** | `--btn-primary-bg: var(--action-primary)` | Permite customização fina sem quebrar consistência global |

## Regras de Ouro de Cor & Contraste
- **Regra 60-30-10:** 60% neutros de fundo/superfície, 30% superfícies secundárias/bordas/texto, 10% cor de destaque (CTA/foco).
- **Dark Mode Real (Não Preto Puro):** Usar superfícies escuras com leve matiz (ex.: `oklch(0.15 0.01 260)`), nunca `#000000` puro com `#FFFFFF` puro (evita *halation* visual).
- **Elevação em Dark Mode:** Superfícies mais elevadas ficam ligeiramente **mais claras** (`+3%` a `+6%` de luminosidade), complementadas por bordas sutis (`1px solid`).
- **Nunca Comunicar Apenas por Cor:** Estados de erro, sucesso ou gráficos devem combinar cor + ícone/texto/padrão (acessível para daltonismo).

## Invariantes
- **Contraste Mínimo WCAG AA:** Todo texto normal >= `4.5:1`; texto grande (`>= 18pt` ou `14pt bold`) e ícones/bordas interativas >= `3:1`.
- **Zero Hex Hardcoded em Componentes:** Componentes devem consumir exclusivamente tokens semânticos.
- **Estados Completos:** Toda cor interativa deve definir `default`, `hover`, `active`, `focus-visible` e `disabled`.

## Interfaces
- `26-ui-design-skill.md` & `71-typography-fonts-skill.md`
- `framework/standards/css_tokens.py` & `frontend_a11y_audit` (MCP)

## Quando Usar
- Ao criar paletas, temas Light/Dark, dashboards, design systems ou auditar acessibilidade visual

## Quando NÃO Usar
- Em serviços puramente headless/CLI

## Anti-Patterns
- ❌ Usar roxo neon saturado sobre fundo escuro sem contraste adequado (clichê de UI gerada por IA)
- ❌ Inverter cores mecanicamente no Dark Mode (`filter: invert(1)`)
- ❌ Usar cinza claro demais (`#9ca3af` sobre `#ffffff` = `2.5:1`, reprova WCAG AA)

## Exemplos

### Exemplo 1: Tokens Semânticos Light & Dark Mode em OKLCH
```css
:root {
  --bg-canvas: oklch(0.985 0.004 250);
  --bg-surface: oklch(1 0 0);
  --text-primary: oklch(0.18 0.015 250);
  --text-secondary: oklch(0.45 0.015 250);
  --border-subtle: oklch(0.90 0.008 250);
  --accent-primary: oklch(0.55 0.21 255);
}

[data-theme="dark"] {
  --bg-canvas: oklch(0.14 0.012 255);
  --bg-surface: oklch(0.19 0.014 255);
  --text-primary: oklch(0.95 0.006 250);
  --text-secondary: oklch(0.72 0.012 250);
  --border-subtle: oklch(0.28 0.015 255);
  --accent-primary: oklch(0.68 0.18 255);
}
```

## Checklist Completo de Implementação e Auditoria

### Fase 1: Arquitetura de Tokens (3 Camadas)
- [ ] Separar estritamente tokens **Primitivos** (escala 50–950 em OKLCH), **Semânticos** (`--bg-canvas`, `--text-primary`, `--border-subtle`) e de **Componente** (`--btn-primary-bg`).
- [ ] Proibir valores hexadecimais/RGB hardcoded em arquivos de componente via linter (Stylelint / ESLint custom rule).
- [ ] Definir paletas completas para estados de feedback: `Brand`, `Neutral`, `Success`, `Warning`, `Danger` e `Info`, cada uma com variantes `bg`, `border`, `text` e `solid`.
- [ ] Garantir proporção visual **60-30-10** (60% neutros de fundo, 30% superfícies/bordas/texto, 10% cor de destaque/CTA).

### Fase 2: Light Mode, Dark Mode & Elevação
- [ ] Declarar `color-scheme: light dark` no `:root` para que scrollbars, inputs nativos e seleções acompanhem o tema.
- [ ] Evitar preto puro (`#000000`) e branco puro (`#FFFFFF`) no Dark Mode; usar superfícies escuras com leve chroma/matiz (`L: 0.13–0.22`) para reduzir *halation*.
- [ ] Implementar elevação no Dark Mode aumentando luminosidade (`+3%` a `+6%` em `L` por nível) + borda sutil (`1px solid var(--border-subtle)`), em vez de depender apenas de `box-shadow`.
- [ ] Dessaturar ligeiramente cores de destaque no Dark Mode (reduzir chroma em OKLCH) para evitar vibração óptica sobre fundos escuros.

### Fase 3: Contraste & Acessibilidade (WCAG / APCA)
- [ ] Auditar 100% dos pares texto/fundo em Light e Dark Mode: mínimo `4.5:1` para texto normal e `3:1` para texto grande (`>= 24px` ou `18.66px bold`) e controles/ícones de UI.
- [ ] Definir todos os 5 estados interativos (`default`, `hover`, `active`, `focus-visible`, `disabled`) com anel de foco (`outline`) de alto contraste (`>= 3:1`).
- [ ] Validar daltonismo (Protanopia, Deuteranopia, Tritanopia): nunca usar apenas cor para indicar erro, sucesso ou séries de gráficos — combinar com ícone, label ou padrão hachurado.
- [ ] Testar suporte a `forced-colors: active` (Windows High Contrast Mode) garantindo que bordas e foco permaneçam visíveis (`transparent` border trick).

## Antes vs Depois (Ruim vs Sênior)

### ❌ Ruim (Cores hardcoded, Dark Mode invertido e contraste falho)
```css
/* Sem tokens semânticos; quebra em Dark Mode e reprova WCAG AA */
.card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  color: #111827;
}

.card-subtitle {
  color: #9ca3af; /* Contraste 2.5:1 em branco -> REPROVA WCAG AA */
}

.btn-danger {
  background: #ff0000; /* Saturado demais, cansa a vista */
  color: #ffffff;
}

/* Gambiarra de Dark Mode */
body.dark {
  background: #000000;
  color: #ffffff;
  filter: invert(1); /* Destrói imagens, avatares e cores de marca */
}
```

### ✅ Sênior (OKLCH, 3 Camadas Semânticas, Elevação Real e Estados Completos)
```css
:root {
  color-scheme: light;
  /* 1. Primitivos */
  --red-600: oklch(0.55 0.21 25);
  --red-700: oklch(0.47 0.20 25);
  --neutral-50: oklch(0.985 0.004 250);
  --neutral-100: oklch(0.96 0.006 250);
  --neutral-600: oklch(0.44 0.015 250);
  --neutral-900: oklch(0.18 0.015 250);

  /* 2. Semânticos */
  --bg-canvas: var(--neutral-50);
  --bg-surface: oklch(1 0 0);
  --text-primary: var(--neutral-900);
  --text-secondary: var(--neutral-600); /* Contraste ~7.1:1 */
  --border-subtle: oklch(0.89 0.008 250);
  --danger-solid: var(--red-600);
  --danger-solid-hover: var(--red-700);
  --focus-ring: oklch(0.55 0.22 255);
}

[data-theme="dark"] {
  color-scheme: dark;
  --bg-canvas: oklch(0.14 0.012 255);
  --bg-surface: oklch(0.19 0.014 255);      /* Elevação +0.05 L */
  --bg-surface-raised: oklch(0.24 0.015 255);
  --text-primary: oklch(0.94 0.006 250);
  --text-secondary: oklch(0.74 0.012 250);  /* Contraste ~8.2:1 */
  --border-subtle: oklch(0.29 0.015 255);
  --danger-solid: oklch(0.62 0.19 25);
  --danger-solid-hover: oklch(0.68 0.18 25);
}

/* 3. Componente */
.btn-danger {
  background: var(--danger-solid);
  color: oklch(0.98 0.005 250);
  border: 1px solid transparent; /* Preserva borda em forced-colors */
}
.btn-danger:hover { background: var(--danger-solid-hover); }
.btn-danger:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
```

## Casos Reais e Cenários de Produção

### Cenário 1: Reprovação em Auditoria de Acessibilidade em Fintech (Badges e Botões Amarelos)
- **Sintoma:** Auditoria externa WCAG 2.1 AA reprovou 38 telas do dashboard por contraste insuficiente em badges de status `Warning` (texto branco `#FFFFFF` sobre amarelo `#F59E0B`, contraste `2.1:1`) e placeholders de inputs (`#9CA3AF` sobre `#FFFFFF`, contraste `2.5:1`).
- **Causa Raiz:** Uso de HSL para gerar a paleta: em HSL, `L=50%` no amarelo é perceptualmente muito mais claro que `L=50%` no azul, enganando o desenvolvedor que assumiu contraste equivalente para texto branco.
- **Resolução:** Migração da paleta para **OKLCH** (onde `L` representa luminosidade perceptual real), alteração de badges `Warning` para fundo suave (`--warning-bg`) com texto escuro (`--warning-text`, contraste `7.4:1`) e ajuste do token `--text-placeholder` para atingir `4.6:1`.

### Cenário 2: Flash of Unstyled Theme (FOUT / White Flash) no Dark Mode
- **Sintoma:** Usuários em Dark Mode viam um clarão branco de ~300ms a cada reload de página em uma aplicação SSR (Next.js/React), gerando reclamações de conforto visual à noite.
- **Causa Raiz:** A preferência de tema era lida do `localStorage` apenas dentro de um `useEffect` após a hidratação do React, renderizando inicialmente com o tema Light padrão.
- **Resolução:** Injeção de um micro-script síncrono inline no `<head>` (antes do primeiro paint) que lê o cookie/localStorage ou `prefers-color-scheme` e aplica `document.documentElement.dataset.theme = 'dark'` imediatamente, combinado com cookie SSR para evitar mismatch de hidratação.

## Edge Cases e Armadilhas Críticas

1. **HSL Engana a Percepção Humana de Luminosidade:** Azul `hsl(240, 100%, 50%)` e Amarelo `hsl(60, 100%, 50%)` têm o mesmo `L=50%`, mas contrastes radicalmente diferentes. **Solução:** Usar **OKLCH** (`oklch(L C H)`) como fonte da verdade para escalas perceptualmente uniformes.
2. **Cores Fora do Gamut sRGB em OKLCH:** Valores altos de chroma (`C > 0.25`) em OKLCH podem ser exibidos em telas Display-P3 (MacBook/iPhone) mas sofrer *clipping* inesperado em monitores sRGB comuns. **Solução:** Testar e manter chroma dentro do gamut sRGB para tokens base ou usar `@media (color-gamut: p3)` progressivamente.
3. **Transparência (`rgba` / `alpha`) Sobre Fundos Variáveis:** Usar `color: rgba(0, 0, 0, 0.5)` como texto secundário pode passar em fundo branco, mas reprovar WCAG quando o componente é colocado dentro de um card cinza ou colorido. **Solução:** Preferir cores sólidas ou `color-mix(in oklch, ...)` testadas contra todos os tokens `--bg-*` permitidos.
4. **Anel de Foco Invisível Sobre Botão da Mesma Cor:** Um botão azul (`--accent-primary`) com `outline` da mesma cor azul sem `outline-offset` fica indistinguível no foco por teclado. **Solução:** Usar `outline-offset: 2px` ou anel duplo (`box-shadow: 0 0 0 2px var(--bg-canvas), 0 0 0 4px var(--focus-ring)`).
5. **Sombras Escuras Desaparecendo no Dark Mode:** `box-shadow: 0 4px 12px rgba(0,0,0,0.1)` é invisível sobre um fundo `oklch(0.14 0.01 255)`, fazendo modais e dropdowns se fundirem ao fundo. **Solução:** No Dark Mode, combinar borda clara sutil (`1px solid oklch(0.32 0.015 255)`) com sombra mais densa (`rgba(0,0,0,0.5)`).
6. **Contraste de Gráficos e Estados Disabled:** Embora WCAG isente elementos *disabled* da regra `4.5:1`, deixá-los com `opacity: 0.2` torna impossível para o usuário ler o que está desabilitado. **Solução:** Manter contraste mínimo prático de `2.5:1–3:1` em estados `disabled` e usar `cursor: not-allowed` + tooltip explicativo quando relevante.

## Métricas de Sucesso
- 100% dos pares texto/fundo aprovados em WCAG 2.1 AA (`>= 4.5:1`)
- 0 cores hardcoded fora do arquivo de tokens

## Referências
- [WCAG 2.1 Contrast Guidelines](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)
- [OKLCH Color Picker & Space](https://oklch.com/)
