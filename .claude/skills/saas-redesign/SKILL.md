---
name: saas-redesign
description: Redesign a Vue 3 app into a modern SaaS-style interface - left vertical sidebar instead of a top nav bar, design tokens, consistent spacing and polished cards/tables/badges. Use when asked to redesign, modernize or restyle a Vue 3 UI, move a top navigation bar into a sidebar, add a collapsible/responsive side nav, or apply a "SaaS", "dashboard" or "admin panel" look to a Vue app.
---

# SaaS Redesign (Vue 3)

Turns an existing Vue 3 app into a SaaS-style layout: fixed left sidebar, slim top bar inside the content column, scrolling content, and a token-driven visual system. This is a **styling and layout** change. Behaviour, data flow and APIs stay exactly as they are.

Reference files in this skill:
- `references/tokens.css` - starter CSS custom properties (spacing, radii, shadows, type, colors, sidebar sizes).
- `references/layout-shell.md` - annotated App shell SFC (sidebar + top bar + content) with the responsive CSS and drawer logic.

## Workflow

### 1. Discover
Before editing anything, collect:
- **Router config** (`src/router/*`, `src/main.js`): every route path and name.
- **Root layout component** (usually `App.vue` or `layouts/*.vue`): what renders the nav, header, and `<router-view>`.
- **Global styles**: `<style>` without `scoped` in App.vue, `src/assets/*.css`, `src/styles/*`. List shared classes (cards, tables, badges, page headers).
- **Nav items**: label, path, how the label is produced (i18n key or hard-coded string), and any utility controls (profile menu, language switcher, theme toggle, notifications).
- **i18n helper**: `vue-i18n`, a custom `useI18n` composable, or none. Note locale file paths.
- **Project rules**: read `CLAUDE.md`, `README`, design docs. Obey palette rules, "no emojis" rules, and **delegation rules** (e.g. "all .vue edits go through a specific agent") - those override this skill.
- **Header-height assumptions**: grep for the header height (`70px`, `64px`, `var(--header-height)`), `position: sticky`, `position: fixed`, `top:`, and dropdowns using `top: calc(100% ...)`.

Write down what the nav renders today so you can confirm nothing is lost at the end.

### 2. Tokens first
Add a `:root` block (in the global stylesheet or the unscoped App.vue style block) built from `references/tokens.css`. **Replace the starter colors with the project's existing palette** - do not introduce a new brand color.

From here on, spacing, radius, shadow, font size and color values refer to tokens (`var(--space-4)`), not raw values. Raw values are acceptable only for one-off geometry (icon sizes, 1px borders, transforms).

### 3. Layout shell
Replace the top nav with the shell from `references/layout-shell.md`:
- **Sidebar** (`aside.sidebar`): fixed, full height, `--sidebar-width` (240px). Brand at the top, `nav` list in the middle (scrolls if long), utility controls (user/profile, language, settings) pinned at the bottom.
- **Top bar** inside the content column: page title and page-level controls (filters, search, actions). Sticky at `top: 0` of the content column.
- **Content**: `main` with padding from tokens and a sensible max width.
- **Responsive**:
  - `>= 1024px`: full sidebar.
  - `768px - 1023px`: icon-only rail, `--sidebar-width-collapsed` (64px). Labels become visually hidden (still available to screen readers and as `title` tooltips).
  - `< 768px`: sidebar becomes an off-canvas drawer, opened by a hamburger button in the top bar, with a backdrop. Close on backdrop click, Escape, and route change.

### 4. Nav items
- Keep every existing route path and the order of items.
- Reuse existing i18n keys. Move any hard-coded label into the locale files (all locales) and use the key.
- Use `router-link`. Style `.router-link-active` (or `.router-link-exact-active` for `/`) with a left accent bar plus a tinted background. `router-link` sets `aria-current="page"` automatically on exact-active; keep it.
- Icons: small inline SVGs (20px, `stroke="currentColor"`, `aria-hidden="true"`). No icon library, **no emojis**.

### 5. Fix positioning that assumed a top header
- Sticky/fixed elements with `top: <old header height>` → `top: 0` relative to the content column (or the new top-bar height if they sit below it).
- Dropdowns/popovers whose trigger now lives at the **bottom of the sidebar** must open **upward** (`bottom: calc(100% + var(--space-2)); top: auto;`) and must not be clipped by `overflow: hidden/auto` on the sidebar. In the collapsed rail, open them to the side (`left: 100%`) or make them `position: fixed`.
- Check `z-index` layering: drawer backdrop < drawer < modals.
- Check full-height calculations like `calc(100vh - 70px)`.
- Child components that react to a shell state class (e.g. `.sidebar-collapsed`) should use a plain descendant selector in scoped CSS: `.sidebar-collapsed .label { display: none }`. **Never `:global(.sidebar-collapsed) .label`** - Vue's scoped compiler drops everything after `:global(...)`, so the rule becomes `.sidebar-collapsed { display: none }` and hides the whole app. After building, grep the CSS bundle for bare shell-class rules.

### 6. Polish existing surfaces
Make these consistent through tokens - styling only:
- Page headers: title size/weight, subtitle color, bottom spacing.
- Cards and stat tiles: one radius (`--radius-lg`), one border color (`--color-border`), one shadow (`--shadow-sm`), padding `--space-6`.
- Grid gaps: `--space-4` (16px) inside groups, `--space-6` (24px) between sections.
- Tables: header background, uppercase small header text, row height ~44-48px, row hover, consistent cell padding.
- Badges: pill radius, small font, status colors from tokens.
- Buttons and form controls: same height, radius, border, and a visible `:focus-visible` ring (`--focus-ring`).

Edit a view's `<style>` only when its local styles conflict with the shared tokens.

### 7. Guardrails
- **Do not change** script logic, props, emits, API calls, store/composable usage, or data flow. Template changes are limited to layout wrappers and nav markup.
- **No new runtime dependencies.**
- Accessibility: `aside` + `nav` with `aria-label`, `aria-current` on the active link, visible focus states, text contrast >= 4.5:1, drawer toggle is a `<button>` with `aria-expanded` and `aria-controls`, keyboard operable.
- Respect `prefers-reduced-motion` for drawer/rail transitions.
- Comment any non-obvious CSS or logic (e.g. why a dropdown opens upward, why a breakpoint is where it is).

### 8. Verify
1. Build: `npm run build` (or the project's build script) succeeds with no new warnings.
2. For every route at **1440px, 900px and 375px**:
   - Correct nav item is highlighted.
   - Layout holds: no horizontal scroll, no overlapping header, content not hidden behind the sidebar.
   - Dropdowns (profile, language) and modals open fully and are not clipped.
   - Drawer opens/closes on mobile via button, backdrop and Escape.
3. Browser console is clean (no Vue warnings, no 404s).
4. Behaviour unchanged: filters still refetch, i18n switching still updates nav labels.
5. Use Playwright (or the project's browser tooling) for screenshots when available; otherwise report what could not be verified and ask the user to check in a browser.
6. Run a code review pass on the diff.
