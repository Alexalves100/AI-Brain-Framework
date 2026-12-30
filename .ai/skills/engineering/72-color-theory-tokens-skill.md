# Color Theory, Semantic Tokens & Contrast Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Engineering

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

## Métricas de Sucesso
- 100% dos pares texto/fundo aprovados em WCAG 2.1 AA (`>= 4.5:1`)
- 0 cores hardcoded fora do arquivo de tokens

## Referências
- [WCAG 2.1 Contrast Guidelines](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)
- [OKLCH Color Picker & Space](https://oklch.com/)
