---
name: aio-neobrutalism
description: |
  Apply the neobrutalism visual style to a web project — detects the tech stack, generates neobrutalism tokens (Tailwind v4, Tailwind v3, plain CSS or CSS-in-JS), ships ready-made shadcn-vue/reka-ui components, and transforms existing UI components to thick black borders, hard shadows and flat vibrant colors. Use only when the user wants the neobrutalism / neo-brutalist / brutalist look. For general UI/UX review or design-system advice use aio-uiux; for dashboards and charts use aio-dashboard-design.
when_to_use: apply neobrutalism, neobrutalism, neo-brutalism, neo-brutalist look, brutalist design, brutalist UI, make it look brutalist, hard shadows, thick black borders, Gumroad-style UI, neobrutalism components, neobrutalism shadcn-vue
argument-hint: "Project path or component to transform"
effort: medium
---

# Neobrutalism Design System Bootstrapper

## Objective Workflow

### Phase 1: DETECT — Identify Project Tech Stack

Scan the project root to determine the web framework and styling approach:

```bash
# Check for package.json, framework config files, CSS preprocessors
ls package.json tsconfig.json vite.config.* next.config.* nuxt.config.* tailwind.config.* postcss.config.* 2>/dev/null
```

Identify:
- **Framework**: React, Vue, Svelte, Next.js, Nuxt, Astro, plain HTML
- **Styling**: Tailwind CSS, CSS Modules, styled-components, Sass/Less, plain CSS
- **Tailwind major version**: read `tailwindcss` in package.json. v4 = `^4` (CSS-first, `@import "tailwindcss"`, usually no `tailwind.config.*`); v3 = `^3` with a `tailwind.config.*` file
- **Component library**: shadcn/ui, Radix, MUI, Vuetify, or none
- **Entry points**: main CSS file, layout files, global styles location

### Phase 2: GENERATE — Create CSS Tokens and Base Styles

Plugin files live under:

```bash
NB="${CLAUDE_PLUGIN_ROOT}/skills/aio-neobrutalism"
```

`$NB/code/base.css` is a **Tailwind v4** stylesheet (`@import "tailwindcss"`, `@import "tw-animate-css"`, `@theme inline`). It only works in a Tailwind v4 build. Pick the path that matches the detected stack:

- **Tailwind v4**: copy `$NB/code/base.css` into the project's main CSS (or import it from there), install `tw-animate-css` (`bun add tw-animate-css` / the project's package manager), and add the fonts below.
- **Tailwind v3**: do NOT copy base.css. Put the `:root` color block from [references/css-variables.md](references/css-variables.md) in the global CSS, then map tokens in `tailwind.config.*` under `theme.extend`: `colors` → `var(--main)`, `var(--background)`, `var(--border)`…; `boxShadow.shadow` → `4px 4px 0 0 var(--border)`; `borderRadius.base` → `0px`; `fontFamily` → Public Sans / Bricolage Grotesque.
- **Plain CSS / CSS Modules / Sass / Less**: do NOT copy base.css. Write a `:root` block with every token from [references/css-variables.md](references/css-variables.md) (colors, `--shadow`, radius, font weights, font families). The `body` / heading / `::selection` rules in base.css's `@layer base` block are plain CSS and can be copied. Use the variables directly in component styles.
- **styled-components / CSS-in-JS**: generate a theme object with the same token values as references/css-variables.md.

Always include the neobrutalism fonts:
```html
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:ital,wght@0,100..900;1,100..900&family=Bricolage+Grotesque:wght@200..800&display=swap" rel="stylesheet" />
```

### Phase 3: APPLY — Transform Existing UI Components

**Vue + shadcn-vue / reka-ui projects**: copy ready-made components instead of restyling by hand. `$NB/code/<name>/` holds ~60 components (button, card, dialog, select, sidebar, table, chart-*, …; `ls "$NB/code"` for the list). Copy each into the project's `src/components/ui/<name>/`. They need Tailwind v4 + base.css and a `cn` helper at `@/lib/utils` (clsx + tailwind-merge, the standard shadcn-vue util). Most import `reka-ui`, `@vueuse/core`, `class-variance-authority` or `lucide-vue-next`; a few need more (`@unovis/vue` + `@unovis/ts` for chart-*, `vaul-vue` for drawer, `embla-carousel-vue` for carousel, `vee-validate` for form, `vue-sonner` for sonner) — read the copied component's imports and install what is missing. Some components import siblings from `@/components/ui/<other>` — copy those too. Other stacks: use the per-component specs in references/*.md.

For all other stacks:

1. List all UI component files in the project (buttons, cards, inputs, modals, nav)
2. For each component, apply the 6 Rules (see reference below):
   - Add thick black borders (2-4px solid #000)
   - Replace soft shadows with hard shadows (4px 4px 0 #000)
   - Remove border-radius or reduce to 0px
   - Replace gradients with solid vibrant colors
   - Increase font weights to 700-900
   - Add press-down or elevate-up interaction patterns
3. Prioritize: buttons first, then cards, then inputs, then navigation

### Phase 4: REVIEW — Show Before/After

For each transformed component:
- Show the **before** state (existing styles)
- Show the **after** state (neobrutalism styles)
- Flag any anti-patterns found (blurred shadows, gradients, excessive radius)
- Verify hover states and `cursor: pointer` on all interactive elements

---

## Reference Material

## The 6 Rules

1. **Thick black borders**: 2-4px solid #000
2. **Hard shadows**: `4px 4px 0 #000` (NEVER blur)
3. **Sharp corners**: 0px border-radius
4. **Vibrant colors**: 2-3 accent colors max, high contrast
5. **Bold typography**: weights 700-900
6. **No gradients**: solid colors only

## Core Tokens

```css
/* Borders */
border: 2px solid #000; /* inputs */
border: 3px solid #000; /* cards, containers */

/* Shadows */
box-shadow: 4px 4px 0 #000; /* standard */
box-shadow: 8px 8px 0 #000; /* modals */

/* Timing */
transition: all 100ms cubic-bezier(0.4, 0, 0.2, 1);
```

## Two Interaction Patterns

### Press-Down (Buttons)

```css
/* Default: elevated */
box-shadow: 4px 4px 0 #000;

/* Hover: lands where shadow was */
hover {
  transform: translate(4px, 4px);
  box-shadow: none;
  background: #000;
  color: #fff;
}

/* Active: tactile feedback */
active {
  scale: 0.95;
}
```

### Elevate-Up (Navigation)

```css
/* Default: flat */
border: transparent;
box-shadow: none;

/* Hover: lifts up */
hover {
  box-shadow: 4px 4px 0 #000;
  transform: translate(-1px, -1px);
  border-color: #000;
}
```

## Anti-Patterns

- Blurred shadows
- Gradients
- Excessive border-radius (>30px)
- More than 3 accent colors
- Transitions >300ms
- Missing hover states on interactive elements
- Missing `cursor: pointer` on clickable elements

## Component References

### Interactive

- [Button](references/button.md) - variants, sizes, states
- [Input](references/input.md) - form inputs, focus
- [Select](references/select.md) - dropdowns, menus
- [Checkbox](references/checkbox.md) - checkboxes, switches

### Containers

- [Card](references/card.md) - static vs clickable
- [Dialog](references/dialog.md) - modals
- [Sheet](references/sheet.md) - slide-over panels
- [Tabs](references/tabs.md) - tab navigation

### Feedback

- [Badge](references/badge.md) - tags, status
- [Alert](references/alert.md) - inline notifications
- [Toast](references/toast.md) - temporary notifications

### Supporting

- [Popover](references/popover.md) - floating content
- [Table](references/table.md) - data tables
- [Label](references/label.md) - typography

### System

- [Base CSS](code/base.css) - complete Tailwind v4 stylesheet (Tailwind v4 projects only; see Phase 2)
- [CSS Variables](references/css-variables.md) - complete tokens
- [Colors](references/colors.md) - palette reference
- [Interaction Patterns](references/interaction-patterns.md) - detailed patterns
- [Affordances](references/affordances.md) - clickable vs static
- [Decorations](references/decorations.md) - sketchy effects

## Resources

- [Research Report](neobrutalism-research-report.md) - comprehensive research
- [Neobrutalism.dev](https://www.neobrutalism.dev/) - ShadCN components
- [NN/G Article](https://www.nngroup.com/articles/neobrutalism/) - definition
