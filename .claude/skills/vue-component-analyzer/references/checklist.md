# Analysis checklist

Each scanner rule is listed with why it matters, how to confirm it, common false positives, and the fix to recommend. The last section covers issues the scanner cannot detect.

## Contents
- Performance: vfor-computed-source, repeated-template-call, vfor-index-key, vfor-missing-key, vfor-with-vif, deep-watch, console-log, eager-route-imports
- Reuse: duplicated-helper, identical-function-body, duplicated-css-rule, direct-http-client, hardcoded-url
- Structure: large-*, options-api, unused-import, unused-component, unreferenced-component
- Beyond the scanner

---

## Performance

### vfor-computed-source
`v-for="x in getItems().slice(0, 5)"` or `v-for="x in list.filter(...)"`.
- **Why:** template expressions re-run on every render of the component, and any reactive change in the component triggers one. The work is repeated and the array identity changes each time, so Vue diffs the whole list again.
- **Confirm:** the function is a method, not a computed, and does real work such as filter, sort or map over non-trivial data.
- **False positive:** a cheap `.slice()` on an already-computed array. It still allocates, but this is low priority.
- **Fix:** a `computed` that returns the final array, or a computed map such as `forecastsByTrend.value.increasing`.

### repeated-template-call
The same method is called with the same arguments 3 or more times per render. Event handlers are already excluded.
- **Why:** each call recomputes the value, while a computed would cache it.
- **Confirm:** the args are identical constants or the same reactive value. Calls that take a loop variable (`fn(item)` in different loops) are per-item and fine. Report those only if the function is expensive.
- **Fix:** one computed, or a computed map for parameterized lookups.

### vfor-index-key
- **Why:** when items are reordered, filtered or inserted, Vue reuses the wrong DOM and component state. This causes subtle bugs as well as wasted work.
- **Confirm:** can the list change order or length (filters, sorting, data reload)? Rows with local state, such as expanded rows or inputs, make it High.
- **Fix:** use a stable unique field: `id`, `sku`, `month`, `quarter`. For nested items without an id, combine fields, for example `` `${order.id}-${item.sku}` ``.

### vfor-missing-key / vfor-with-vif
- `v-if` on the same element as `v-for`: in Vue 3, `v-if` is evaluated first, so the loop variable is not in scope in the condition. This is a correctness bug, not only a performance one. Fix it by filtering in a computed, or by moving the `v-if` to a wrapping `<template>`.

### deep-watch
- **Why:** a deep watcher walks the whole object graph on every change.
- **Fix:** watch the specific getters, `() => obj.a`, or an array of refs.

### console-log
Low impact on its own, but it is noise in production. Batch all of these into one finding.

### eager-route-imports
- **Why:** every view ships in the initial bundle.
- **Fix:** `component: () => import('./views/Orders.vue')`. Keep Dashboard, the landing route, eager. This is low effort, with medium impact as the app grows.

---

## Reuse

### duplicated-helper / identical-function-body
- **Confirm:** diff the bodies. Copies that are identical are an easy move into `utils/`. Copies with different output, such as date formats or locale handling, need one helper with options, and the report must name the behavior change.
- **Fix:** a pure function in `utils/<topic>.js`, or a composable when it needs reactive state such as the current locale from `useI18n`. Name the target file and the function signature.

### duplicated-css-rule
The scanner groups identical rules by the set of files they appear in.
- **Confirm:** look at the markup too. Shared CSS plus a shared template skeleton (overlay → container → header with close button → body → footer) means a missing base component, not just missing CSS.
- **Fix:** prefer a `BaseModal.vue` with `header`, `default` and `footer` slots that owns the Teleport, overlay, close button and Escape handling. Move shared utility classes into the global styles in `App.vue` only when there is no component to extract.

### direct-http-client / hardcoded-url
Bypassing `api.js` loses the central base URL, error handling and the filter params convention. Fix it by adding or using the `api.*` method and removing the axios import.

---

## Structure

### large-total / large-template / large-script
Size alone is not a finding. It becomes one when you can name the cohesive pieces that would come out, such as a KPI grid, an SVG donut chart, a shortages table, or the data-loading logic. List them with rough line ranges and what each would take as props and events. Style-heavy files with a modest template and script are usually fine.

### options-api
This is a consistency and reuse issue: Options API components cannot use the project's composables in the same way. Recommend converting when the component also has other findings, such as direct HTTP calls or hand-rolled formatting, so that a single PR can fix all of them.

### unused-import / unused-component
Confirm by searching the template for both PascalCase and kebab-case uses. These are quick wins, so batch them.

### unreferenced-component
The file is not imported anywhere. Ask whether it is dead or planned work. Do not recommend deletion outright; say "confirm and delete".

---

## Beyond the scanner (read the code)

- **Method used as derived state:** functions such as `getTotal()` or `getStatusCount(s)` called in the template should become a `computed`.
- **Watcher fan-out:** several watchers or `watch([...filters])` each call `loadData`. Check for double fetches on a single filter change and for missing request cancellation, which can let a stale response overwrite a fresh one.
- **Loading boilerplate:** the `loading`/`error`/`try`/`finally` pattern copied across views. Suggest `useAsyncData(fetcher, deps)` in `composables/` only if it appears 3 or more times.
- **Prop drilling:** filters passed down as props when `useFilters()` is available.
- **Large replaced-only arrays:** `ref([])` that is only ever reassigned, never mutated in place, can be `shallowRef` to skip deep reactivity. This mainly matters for the roughly 250 orders.
- **Render-path math:** SVG path or percentage calculations in template functions should be precomputed in a computed array.
- **Static content:** large static blocks can use `v-once`. Long rows that rarely change can use `v-memo`. Mention these only when the list is long.
- **Inline objects and functions in props passed to children** cause child re-renders. These matter only for heavy children.
