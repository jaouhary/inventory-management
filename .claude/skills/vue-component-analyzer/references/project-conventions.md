# Project conventions (inventory-management client)

Check suggestions against this file so the fixes you recommend reuse what already exists.
If the code has drifted from what's written here, trust the code and mention the drift.

## Layout
- `client/src/main.js`: creates the router. Routes: `/` Dashboard, `/inventory`, `/orders`, `/demand`, `/spending`, `/reports`. Views are imported eagerly.
- `client/src/App.vue`: app shell (sidebar, filter bar, profile/tasks modals) plus the global, unscoped styles and design tokens.
- `client/src/views/*.vue`: one per route. `Backlog.vue` exists but isn't routed or imported; check before calling it dead, because the user may plan to use it.
- `client/src/components/*.vue`: modals (`*DetailModal`, `PurchaseOrderModal`, `TasksModal`, `ProfileDetailsModal`), `FilterBar`, `LanguageSwitcher`, `ProfileMenu`.

## Shared code to reuse in fixes
| Need | Use | Notes |
|------|-----|-------|
| HTTP | `src/api.js` (`api.getOrders(filters)`, …) | Components should never import axios or hardcode `http://localhost:8001`. A missing endpoint wrapper belongs in api.js. |
| Global filters | `composables/useFilters.js` | Module-level refs (`selectedPeriod`, `selectedLocation`, `selectedCategory`, `selectedStatus`), plus `getCurrentFilters()`, `hasActiveFilters`, `resetFilters()`. The state is shared across all components. |
| i18n | `composables/useI18n.js` | `t(key, params)`, `currentLocale`, `currentCurrency`, `translateProductName`, `translateCustomerName`, `translateWarehouse`. Strings live in `locales/en.js` and `locales/ja.js`; new strings need both. |
| Money | `utils/currency.js` | `formatCurrency(amount, currency)` (0 decimals) and `formatCurrencyWithDecimals(amount, currency, decimals)`. JPY converts at a fixed rate. Ad-hoc `'$' + toLocaleString()` code ignores the JPY setting. |
| User/tasks | `composables/useAuth.js` | Holds the mock current user and tasks. |

**Known trap: a currency symbol without conversion.** Several components define `currencySymbol = currentCurrency === 'JPY' ? '¥' : '$'` and print the raw USD number next to it. In Japanese mode this shows `¥1,234` for $1,234 (150x off), while `formatCurrency` on the same page converts. Treat every `currencySymbol` computed as a correctness finding (fix: `formatCurrency`/`formatCurrencyWithDecimals`), not just as duplication. Check the scanner's `currency-symbol-no-conversion` hits.

There is **no shared date helper**. `formatDate` is reimplemented in several components with different formats and locale handling, so that's the classic "extract a `utils/date.js`" finding. Diff the copies before claiming they're identical.

## House rules that shape recommendations
- Use the Composition API throughout (every component does today). Flag any Options API component as an outlier. Both `<script setup>` and `setup()` appear; either is fine, so don't recommend converting between them for its own sake.
- `v-for` keys must be stable ids (`sku`, `id`, `month`), never the index.
- Validate dates before calling `.getMonth()` and similar.
- Charts are custom SVG and layouts use CSS Grid. Don't suggest adding a chart library.
- No emojis in the UI.
- Any `.vue` change is delegated to the `vue-expert` subagent, so frame fixes as instructions it can follow.
- Data sizes (they help judge real cost): about 250 orders, 32 inventory SKUs, and small lists for demand, backlog and spending. Per-render cost matters for orders, and mostly doesn't for the others.
