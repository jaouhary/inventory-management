---
name: vue-component-analyzer
description: Analyze the structure of this project's Vue 3 components and produce a ranked report of performance and code-reuse optimizations, without changing code. Use whenever the user asks to audit, analyze, review or "look over" Vue components or views; asks why a page or component is slow or re-renders too much; wants to find duplicated code, copy-pasted helpers or styles, or things to extract into composables or shared components; asks which components are too big or should be split; or wants a refactoring plan for the client/src frontend, even if they don't say "analyze". Prefer this over /optimize when the user wants findings or a plan for the Vue frontend rather than edits across the whole codebase.
---

# Vue Component Analyzer

Produce an evidence-backed report of the highest-value performance and reuse improvements in the Vue 3 frontend (`client/src`). The report is the deliverable: **do not edit code**. Project rules route every `.vue` change through the `vue-expert` subagent, so this skill's job is to tell the user (and later vue-expert) exactly what to change, where and why.

## Workflow

### 1. Scope

Default scope is all of `client/src`. If the user names a component, view or area ("the modals", "Dashboard"), still run the scanner on all of `client/src`: duplication only shows up across files. Then report only on that scope, plus any cross-file findings it takes part in.

### 2. Run the scanner

```bash
python3 .claude/skills/vue-component-analyzer/scripts/scan_components.py client/src
```

Add `--format json` if you want to post-process. It reports, per component, its size by block and its API style (`script-setup`, `composition-setup()` or `options`). It also flags rule hits, plus cross-file findings: duplicated helpers, identical function bodies, copied CSS rules, unreferenced components and eagerly loaded routes.

The scanner is regex-based, so treat every hit as a **lead to verify**, not a finding. It is there to make sure nothing obvious is missed and that runs are consistent. Your judgment decides what goes in the report.

### 3. Verify each lead by reading the code

Open the flagged lines. For each lead, decide if it is real and whether it matters, using `references/checklist.md`. That file covers every rule: why it matters, how to confirm it, typical false positives and the idiomatic fix. Drop false positives silently. Do not pad the report.

Things to watch for:
- **Real cost.** A method called 4x in a template over 5 items is noise. A `.filter()` over 250 orders inside a `v-for`, re-run whenever any reactive state changes, is not. Look at data sizes (`server/data/*.json`) when cost depends on them.
- **Index keys.** These only matter when the list can reorder, filter or have items inserted. A static list rendered once is low priority.
- **Duplicated helpers.** These are only worth merging if they behave the same. Diff them first: two `formatDate`s with different output formats or locale handling are a behavior change to merge, so say so.
- **Large files.** These are only a problem if they hold more than one responsibility. Name the pieces that would come out.

### 4. Look beyond the scanner

Read the biggest components (top of the scanner's size list) and the ones in scope, and check for the things a regex can't see (details in the checklist):
- Methods used as derived state where a `computed` would cache, and computeds or watchers that do too much.
- Watchers that only sync derived state (should be a `computed`). Watcher fan-out where several watchers trigger the same load.
- Repeated data-loading boilerplate (`loading`/`error`/try-catch-finally) that wants a composable.
- Near-duplicate components, such as several modals sharing a shell, that want a base component with slots.
- Prop drilling where a composable (like `useFilters`) already exists.
- Large reactive arrays that are only replaced, never mutated (`shallowRef`).
- Expensive work in render paths, like SVG chart math or formatting inside loops.
- API calls bypassing `src/api.js`, and filter handling bypassing `useFilters`.

Check the project's own helpers before proposing a new one (`references/project-conventions.md`). A suggestion to "create a currency formatter" when `utils/currency.js` exists is wrong.

### 5. Write the report

Rank findings by **impact ÷ effort**, not by file order. Merge findings that share one fix: six `formatDate` copies is one finding, and five modals with copied CSS plus copied markup is one "extract BaseModal" finding.

Use this structure:

```markdown
# Vue component analysis: <scope>

## Summary
<2–4 sentences: overall health, the 2–3 changes worth doing first, rough total effort.>

| # | Finding | Type | Impact | Effort | Files |
|---|---------|------|--------|--------|-------|
| 1 | ... | Performance / Reuse / Structure / Correctness | High/Med/Low | S/M/L | n |

## Findings

### 1. <Imperative title, e.g. "Cache trend groups in Demand.vue with computed">
**Type:** Performance · **Impact:** High · **Effort:** S
**Where:** `client/src/views/Demand.vue:17`, `:21`, `:36`
**Problem:** <what happens now and what it costs, concretely>
**Fix:** <specific change, naming the existing helper/composable to reuse>
```<lang>
<short before → after sketch, only when it clarifies>
```
**Watch out:** <behavior differences, i18n/currency gotchas, tests to run; omit if none>

## Not worth changing
<Brief bullets for scanner leads you checked and rejected, with the reason. This shows the
scan was verified and stops someone "fixing" them later.>

## Next steps
<Suggest handing the top items to the vue-expert agent, grouped into sensible PR-sized batches.>
```

Effort guide: **S** is under 30 minutes and one file. **M** is a few files or a new composable or component. **L** is a cross-cutting refactor or needs new tests.

Keep the report self-contained and skimmable. Use clickable `path:line` references on everything, including side notes and "Not worth changing" bullets, so that a reader or vue-expert can jump straight to the code. A finding that only names a file is hard to act on. Add no filler.

Correctness bugs often turn up during the analysis, for example wrong numbers in one locale or a chart drawn at the wrong scale. Report them too, marked **Type:** Correctness, because they are usually worth more than the optimization that uncovered them. If the user asked for a file, save it where they said. Otherwise, reply with the report in the conversation.
