# Layout shell reference

An annotated App shell for Vue 3 (Composition API, `<script setup>`). Adapt names, nav items and utility components to the project. Tokens come from `tokens.css`.

## Structure

```
.app-shell
├── aside#app-sidebar.sidebar          fixed, full height
│   ├── .sidebar-brand                 logo / app name
│   ├── nav.sidebar-nav[aria-label]    route links (scrolls if long)
│   └── .sidebar-footer                profile menu, language switcher, ...
├── .sidebar-backdrop                  mobile only, when drawer open
└── .app-body                          offset by sidebar width
    ├── header.topbar                  sticky top: 0; toggle + title + page controls
    └── main.main-content              scrolling content
```

## SFC skeleton

```vue
<template>
  <div class="app-shell" :class="{ 'drawer-open': drawerOpen }">
    <aside id="app-sidebar" class="sidebar">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">A</span>
        <span class="brand-name sidebar-label">App name</span>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.main')">
        <!-- router-link adds aria-current="page" on exact-active by default -->
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :title="t(item.labelKey)"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
               stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span class="sidebar-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- Existing utility components go here unchanged; give them an
             "upward" / "placement" prop or a parent class so their dropdowns
             open above the trigger. -->
        <LanguageSwitcher />
        <ProfileMenu />
      </div>
    </aside>

    <div v-if="drawerOpen" class="sidebar-backdrop" @click="drawerOpen = false" />

    <div class="app-body">
      <header class="topbar">
        <button
          class="drawer-toggle"
          type="button"
          :aria-expanded="drawerOpen"
          aria-controls="app-sidebar"
          :aria-label="t('nav.toggleMenu')"
          @click="drawerOpen = !drawerOpen"
        >
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
               stroke-width="2" stroke-linecap="round" aria-hidden="true">
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <!-- page-level controls, e.g. <FilterBar /> -->
      </header>

      <main class="main-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const drawerOpen = ref(false)

// Close the mobile drawer whenever navigation happens so the new page is visible.
watch(() => route.fullPath, () => { drawerOpen.value = false })

// Escape closes the drawer (keyboard users have no backdrop to click).
const onKey = (e) => { if (e.key === 'Escape') drawerOpen.value = false }
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

// Icons are single-path 24x24 outlines; keep them inline (no icon dependency).
const navItems = [
  { to: '/', labelKey: 'nav.overview', icon: 'M3 12l9-8 9 8M5 10v10h14V10' },
  // ...
]
</script>
```

## CSS

```css
.app-shell { min-height: 100vh; background: var(--color-bg); }

/* ---- Sidebar ---- */
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  color: var(--sidebar-text);
  border-right: 1px solid var(--sidebar-border);
  z-index: var(--z-sidebar);
  transition: width var(--transition-base), transform var(--transition-base);
}
.sidebar-brand {
  display: flex; align-items: center; gap: var(--space-3);
  height: var(--topbar-height);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
  color: var(--sidebar-text-active);
  font-weight: var(--weight-semibold);
}
.sidebar-nav {
  flex: 1;
  overflow-y: auto;          /* long nav scrolls; footer stays pinned */
  padding: var(--space-3) var(--space-2);
  display: flex; flex-direction: column; gap: var(--space-1);
}
.nav-item {
  position: relative;
  display: flex; align-items: center; gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  transition: background var(--transition-fast), color var(--transition-fast);
}
.nav-item:hover { background: var(--sidebar-item-hover); color: var(--sidebar-text-active); }
.nav-item:focus-visible { outline: none; box-shadow: 0 0 0 2px var(--sidebar-accent); }
/* For "/" use .router-link-exact-active only, otherwise it matches every route. */
.nav-item.router-link-exact-active,
.nav-item.router-link-active:not([href="/"]) {
  background: var(--sidebar-item-active);
  color: var(--sidebar-text-active);
}
.nav-item.router-link-exact-active::before,
.nav-item.router-link-active:not([href="/"])::before {
  content: '';
  position: absolute; left: calc(-1 * var(--space-2)); top: 8px; bottom: 8px;
  width: 3px; border-radius: 0 3px 3px 0;
  background: var(--sidebar-accent);
}
.nav-icon { width: 20px; height: 20px; flex-shrink: 0; }
.sidebar-footer {
  padding: var(--space-3);
  border-top: 1px solid var(--sidebar-border);
  display: flex; flex-direction: column; gap: var(--space-2);
}
/* Dropdowns triggered from the footer must open upward and not be clipped. */
.sidebar-footer .dropdown-menu { top: auto; bottom: calc(100% + var(--space-2)); }

/* ---- Content column ---- */
.app-body {
  margin-left: var(--sidebar-width);
  min-width: 0;              /* lets wide tables scroll instead of stretching */
  transition: margin-left var(--transition-base);
}
.topbar {
  position: sticky; top: 0;
  z-index: var(--z-topbar);
  min-height: var(--topbar-height);
  display: flex; align-items: center; gap: var(--space-4);
  padding: 0 var(--space-6);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.drawer-toggle { display: none; }
.main-content {
  padding: var(--space-6);
  max-width: 1600px;
}

/* ---- Tablet: icon rail ---- */
@media (max-width: 1023px) {
  .sidebar { width: var(--sidebar-width-collapsed); }
  .app-body { margin-left: var(--sidebar-width-collapsed); }
  /* Visually hide labels but keep them for screen readers. */
  .sidebar-label {
    position: absolute; width: 1px; height: 1px; overflow: hidden;
    clip: rect(0 0 0 0); white-space: nowrap;
  }
  .nav-item { justify-content: center; padding: 0; }
  /* In the rail, footer dropdowns open to the right of the sidebar. */
  .sidebar-footer .dropdown-menu { left: calc(100% + var(--space-2)); bottom: 0; }
}

/* ---- Mobile: off-canvas drawer ---- */
@media (max-width: 767px) {
  .sidebar { width: var(--sidebar-width); transform: translateX(-100%); }
  .drawer-open .sidebar { transform: translateX(0); box-shadow: var(--shadow-lg); }
  /* Labels come back because the drawer is full width. */
  .sidebar-label { position: static; width: auto; height: auto; clip: auto; }
  .nav-item { justify-content: flex-start; padding: 0 var(--space-3); }
  .sidebar-footer .dropdown-menu { left: 0; bottom: calc(100% + var(--space-2)); }
  .app-body { margin-left: 0; }
  .drawer-toggle {
    display: inline-flex; align-items: center; justify-content: center;
    width: 36px; height: 36px;
    border: 1px solid var(--color-border); border-radius: var(--radius-md);
    background: var(--color-surface); color: var(--color-text);
  }
  .sidebar-backdrop {
    position: fixed; inset: 0;
    background: rgba(15, 23, 42, 0.45);
    z-index: var(--z-backdrop);
  }
  .topbar, .main-content { padding-left: var(--space-4); padding-right: var(--space-4); }
}
```

## Shared surface rules (token-driven)

```css
.page-header { margin-bottom: var(--space-6); }
.page-header h2 { font-size: var(--text-2xl); font-weight: var(--weight-semibold); color: var(--color-text); }
.page-header p { color: var(--color-text-muted); font-size: var(--text-sm); margin-top: var(--space-1); }

.card, .stat-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  padding: var(--space-6);
}
.stats-grid { display: grid; gap: var(--space-4); grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); margin-bottom: var(--space-6); }

.table-container { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th {
  text-align: left; padding: var(--space-3) var(--space-4);
  font-size: var(--text-xs); font-weight: var(--weight-semibold);
  text-transform: uppercase; letter-spacing: 0.04em;
  color: var(--color-text-muted); background: var(--color-surface-muted);
  border-bottom: 1px solid var(--color-border);
}
td { padding: var(--space-3) var(--space-4); height: 48px; border-bottom: 1px solid var(--color-border); font-size: var(--text-sm); }
tbody tr:hover { background: var(--color-surface-muted); }

.badge {
  display: inline-flex; align-items: center;
  padding: 2px var(--space-2); border-radius: var(--radius-full);
  font-size: var(--text-xs); font-weight: var(--weight-medium);
}
.badge.success { background: var(--color-success-soft); color: var(--color-success-text); }
.badge.info    { background: var(--color-info-soft);    color: var(--color-info-text); }
.badge.warning { background: var(--color-warning-soft); color: var(--color-warning-text); }
.badge.danger  { background: var(--color-danger-soft);  color: var(--color-danger-text); }

button:focus-visible, input:focus-visible, select:focus-visible, a:focus-visible {
  outline: none; box-shadow: var(--focus-ring);
}
```
