<template>
  <div
    class="app-shell"
    :class="{
      'drawer-open': drawerOpen,
      'sidebar-collapsed': railMode,
      'sidebar-overlay': overlayMode
    }"
  >
    <aside id="app-sidebar" class="sidebar">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">C</span>
        <div class="brand-text sidebar-label">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.main')">
        <!--
          "/" must only be highlighted on an exact match, otherwise it matches every route.
          router-link adds .router-link-exact-active and aria-current="page" for us.
        -->
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :title="t(item.labelKey)"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
               stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path v-for="d in item.icon" :key="d" :d="d" />
          </svg>
          <span class="sidebar-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <!-- Hidden below 768px (the drawer has its own toggle in the top bar). -->
      <button
        class="collapse-toggle"
        type="button"
        aria-controls="app-sidebar"
        :aria-expanded="sidebarCollapsed ? 'false' : 'true'"
        :aria-label="collapseLabel"
        :title="collapseLabel"
        @click="toggleSidebar"
      >
        <svg class="collapse-icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M15 6l-6 6 6 6" />
        </svg>
        <span class="sidebar-label">{{ collapseLabel }}</span>
      </button>

      <div class="sidebar-footer">
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div v-if="drawerOpen" class="sidebar-backdrop" @click="drawerOpen = false"></div>

    <div class="app-body">
      <header class="topbar">
        <button
          class="drawer-toggle"
          type="button"
          :aria-expanded="drawerOpen ? 'true' : 'false'"
          aria-controls="app-sidebar"
          :aria-label="t('nav.toggleMenu')"
          @click="drawerOpen = !drawerOpen"
        >
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
               stroke-width="2" stroke-linecap="round" aria-hidden="true">
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <FilterBar />
      </header>

      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, watch, onMounted, onBeforeUnmount, computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Mobile drawer state (only visible below 768px; harmless elsewhere)
    const route = useRoute()
    const drawerOpen = ref(false)

    // ---- Collapsible sidebar (icon rail) ----
    const STORAGE_KEY = 'sidebarCollapsed'
    const mobileQuery = window.matchMedia('(max-width: 767px)')
    const desktopLargeQuery = window.matchMedia('(min-width: 1024px)')
    const isMobile = ref(mobileQuery.matches)
    const isDesktop = ref(desktopLargeQuery.matches)

    // localStorage can throw (privacy mode) or hold junk; only accept the exact strings we write.
    const readStoredCollapsed = () => {
      try {
        const v = window.localStorage.getItem(STORAGE_KEY)
        return v === 'true' ? true : v === 'false' ? false : null
      } catch (err) {
        return null
      }
    }
    const storeCollapsed = (value) => {
      try {
        window.localStorage.setItem(STORAGE_KEY, String(value))
      } catch (err) {
        // Preference just won't persist
      }
    }

    // The stored preference only applies at >= 1024px. Tablets always start as a rail because
    // there is not enough width for a 240px sidebar next to the tables, so a "expanded" choice
    // made on a desktop must not carry over.
    const defaultCollapsed = () => (isDesktop.value ? readStoredCollapsed() === true : true)
    const sidebarCollapsed = ref(defaultCollapsed())

    // Below 768px the off-canvas drawer is used, which always shows labels, so rail mode is ignored.
    const railMode = computed(() => sidebarCollapsed.value && !isMobile.value)
    // Tablet + expanded: the sidebar floats over the content (margin stays 64px). Pushing the
    // content would reflow every table/chart on toggle and squeeze the page.
    const overlayMode = computed(() => !isMobile.value && !isDesktop.value && !sidebarCollapsed.value)

    const collapseLabel = computed(() =>
      sidebarCollapsed.value ? t('nav.expandSidebar') : t('nav.collapseSidebar')
    )

    const toggleSidebar = () => {
      sidebarCollapsed.value = !sidebarCollapsed.value
      if (isDesktop.value) storeCollapsed(sidebarCollapsed.value)
    }

    // Tablet overlay auto-collapses so it never lingers over the content.
    const collapseOverlay = () => {
      if (overlayMode.value) sidebarCollapsed.value = true
    }

    // Close the drawer on navigation so the new page is visible
    watch(() => route.fullPath, () => {
      drawerOpen.value = false
      collapseOverlay()
    })

    // Escape closes the drawer (keyboard users have no backdrop to click)
    const onKeydown = (e) => {
      if (e.key === 'Escape') {
        drawerOpen.value = false
        collapseOverlay()
      }
    }

    // Click outside the expanded tablet overlay collapses it. Dropdowns are inside the sidebar DOM.
    const onDocumentClick = (e) => {
      if (!overlayMode.value) return
      const sidebar = document.getElementById('app-sidebar')
      if (sidebar && !sidebar.contains(e.target)) sidebarCollapsed.value = true
    }

    // Crossing a breakpoint resets to that range's default.
    const onRangeChange = () => {
      isMobile.value = mobileQuery.matches
      isDesktop.value = desktopLargeQuery.matches
      sidebarCollapsed.value = defaultCollapsed()
    }

    // Reset the drawer when the viewport grows past the mobile breakpoint, otherwise a stale
    // open state (and backdrop) would reappear after shrinking again.
    const desktopQuery = window.matchMedia('(min-width: 768px)')
    const onBreakpoint = (e) => { if (e.matches) drawerOpen.value = false }

    onMounted(() => {
      window.addEventListener('keydown', onKeydown)
      document.addEventListener('click', onDocumentClick)
      desktopQuery.addEventListener('change', onBreakpoint)
      mobileQuery.addEventListener('change', onRangeChange)
      desktopLargeQuery.addEventListener('change', onRangeChange)
    })
    onBeforeUnmount(() => {
      window.removeEventListener('keydown', onKeydown)
      document.removeEventListener('click', onDocumentClick)
      desktopQuery.removeEventListener('change', onBreakpoint)
      mobileQuery.removeEventListener('change', onRangeChange)
      desktopLargeQuery.removeEventListener('change', onRangeChange)
    })

    // Same paths and order as the old top nav. Icons are 24x24 stroke paths (no icon library).
    const navItems = [
      { to: '/', labelKey: 'nav.overview', icon: ['M4 4h7v7H4z', 'M13 4h7v4h-7z', 'M13 10h7v10h-7z', 'M4 13h7v7H4z'] },
      { to: '/inventory', labelKey: 'nav.inventory', icon: ['M21 8l-9-5-9 5 9 5 9-5z', 'M3 8v8l9 5 9-5V8', 'M12 13v8'] },
      { to: '/orders', labelKey: 'nav.orders', icon: ['M6 3h12l2 4v13a1 1 0 01-1 1H5a1 1 0 01-1-1V7l2-4z', 'M4 7h16', 'M9 11a3 3 0 006 0'] },
      { to: '/spending', labelKey: 'nav.finance', icon: ['M12 3v18', 'M16.5 7.5C16 6 14.5 5 12 5S8 6.2 8 8c0 4 8.5 2.5 8.5 7 0 1.8-1.8 3-4.5 3s-4.2-1-4.7-2.5'] },
      { to: '/demand', labelKey: 'nav.demandForecast', icon: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'] },
      { to: '/reports', labelKey: 'nav.reports', icon: ['M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8l-5-5z', 'M14 3v5h5', 'M9 13h6', 'M9 17h6'] }
    ]

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      drawerOpen,
      sidebarCollapsed,
      railMode,
      overlayMode,
      collapseLabel,
      toggleSidebar,
      navItems,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ---- Design tokens (palette derived from the previous design) ---- */
:root {
  /* Spacing - 4px scale */
  --space-0: 0;
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;
  --space-12: 3rem;

  --radius-sm: 4px;
  --radius-md: 6px;
  --radius-lg: 10px;
  --radius-xl: 14px;
  --radius-full: 9999px;

  --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --shadow-lg: 0 12px 32px rgba(15, 23, 42, 0.12);

  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 0.9375rem;
  --text-lg: 1.125rem;
  --text-xl: 1.375rem;
  --text-2xl: 1.875rem;
  --text-stat: 2.25rem;
  --weight-normal: 400;
  --weight-medium: 500;
  --weight-semibold: 600;
  --weight-bold: 700;

  /* Neutrals (slate) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-muted: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-body: #334155;
  --color-text-muted: #64748b;
  --color-text-subtle: #475569;

  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;

  /* Status: green / blue / yellow(orange) / red */
  --color-success: #059669;
  --color-success-soft: #d1fae5;
  --color-success-text: #065f46;
  --color-info: #2563eb;
  --color-info-soft: #dbeafe;
  --color-info-text: #1e40af;
  --color-warning: #ea580c;
  --color-warning-soft: #fed7aa;
  --color-warning-text: #92400e;
  --color-danger: #dc2626;
  --color-danger-soft: #fecaca;
  --color-danger-text: #991b1b;
  --color-danger-bg: #fef2f2;
  --color-neutral-soft: #e0e7ff;
  --color-neutral-text: #3730a3;

  /* Sidebar */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --sidebar-bg: #0f172a;
  --sidebar-text: #cbd5e1;
  --sidebar-text-active: #ffffff;
  --sidebar-item-hover: rgba(255, 255, 255, 0.06);
  --sidebar-item-active: rgba(255, 255, 255, 0.10);
  --sidebar-accent: #60a5fa;
  --sidebar-border: rgba(255, 255, 255, 0.08);

  --topbar-height: 56px;
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.35);

  /* Layering: backdrop < sidebar < dropdown < modals.
     Existing modal components hard-code z-index 1000/2000, which stays above all of these.
     --z-dropdown only orders things inside the sidebar's own stacking context (the sidebar is
     fixed with a z-index); it does not lift dropdowns above the topbar or modals. */
  --z-topbar: 20;
  --z-backdrop: 40;
  --z-sidebar: 50;
  --z-dropdown: 60;

  --transition-fast: 120ms ease;
  --transition-base: 200ms ease;
}

@media (prefers-reduced-motion: reduce) {
  :root {
    --transition-fast: 0ms;
    --transition-base: 0ms;
  }
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  background: var(--color-bg);
  color: var(--color-text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ---- Shell ---- */
.app-shell {
  min-height: 100vh;
}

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
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-height);
  flex-shrink: 0;
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
  color: var(--sidebar-text-active);
}

.brand-mark {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: #ffffff;
  font-weight: var(--weight-bold);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  font-size: var(--text-sm);
  font-weight: var(--weight-bold);
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--sidebar-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  /* Long nav scrolls; footer stays pinned. Dropdowns live in the footer, so they are not clipped by this. */
  overflow-y: auto;
  padding: var(--space-3) var(--space-2);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  transition: background var(--transition-fast), color var(--transition-fast);
}

.nav-item:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.nav-item:focus-visible {
  outline: none;
  box-shadow: 0 0 0 2px var(--sidebar-accent);
}

/* "/" is a prefix of every route, so it only counts as active on an exact match;
   other items use the (prefix) active class too so nested routes keep them highlighted. */
.nav-item.router-link-exact-active,
.nav-item.router-link-active:not([href="/"]) {
  background: var(--sidebar-item-active);
  color: var(--sidebar-text-active);
}

.nav-item.router-link-exact-active::before,
.nav-item.router-link-active:not([href="/"])::before {
  content: '';
  position: absolute;
  left: calc(-1 * var(--space-2));
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--sidebar-accent);
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.sidebar-footer {
  flex-shrink: 0;
  padding: var(--space-3);
  border-top: 1px solid var(--sidebar-border);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

/* ---- Content column ---- */
.app-body {
  margin-left: var(--sidebar-width);
  /* Lets wide tables scroll instead of stretching the page */
  min-width: 0;
  transition: margin-left var(--transition-base);
}

/* The only sticky element in the content column; FilterBar lives inside it
   and must not be sticky itself. */
.topbar {
  position: sticky;
  top: 0;
  z-index: var(--z-topbar);
  min-height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: 0 var(--space-6);
  background: var(--color-bg);
  border-bottom: 1px solid var(--color-border);
}

.topbar > :last-child {
  flex: 1;
  min-width: 0;
}

.drawer-toggle {
  display: none;
}

.main-content {
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: var(--space-6);
}

/* Icon rail, driven by .sidebar-collapsed on the shell (user toggle, or the default at 768-1023px).
   The class is never applied below 768px, where the off-canvas drawer is used instead. */
.sidebar-collapsed .sidebar { width: var(--sidebar-width-collapsed); }
.sidebar-collapsed .app-body { margin-left: var(--sidebar-width-collapsed); }

/* Visually hide labels but keep them for screen readers (links also carry a title tooltip). */
.sidebar-collapsed .sidebar-label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}
.sidebar-collapsed .sidebar-brand { justify-content: center; padding: 0; }
.sidebar-collapsed .nav-item,
.sidebar-collapsed .collapse-toggle { justify-content: center; padding: 0; }

/* Expanded sidebar at 768-1023px floats over the content: the margin stays at the rail width
   so the page does not reflow, and the shadow separates it from the content underneath. */
.sidebar-overlay .app-body { margin-left: var(--sidebar-width-collapsed); }
.sidebar-overlay .sidebar { box-shadow: var(--shadow-lg); }

.collapse-toggle {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  margin: 0 var(--space-2) var(--space-2);
  padding: 0 var(--space-3);
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  cursor: pointer;
  transition: background var(--transition-fast), color var(--transition-fast);
}
.collapse-toggle:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}
.collapse-toggle:focus-visible {
  outline: none;
  box-shadow: 0 0 0 2px var(--sidebar-accent);
}
.collapse-icon {
  flex-shrink: 0;
  transition: transform var(--transition-base);
}
/* Chevron points left to collapse, right to expand. */
.sidebar-collapsed .collapse-icon { transform: rotate(180deg); }

/* Below 768px the rail is replaced by an off-canvas drawer toggled from the top bar. */
@media (max-width: 767px) {
  /* visibility:hidden removes the closed drawer from the tab order and the accessibility tree.
     On close, visibility flips only after the slide-out finishes (delay); on open it flips immediately. */
  .sidebar {
    width: var(--sidebar-width);
    transform: translateX(-100%);
    visibility: hidden;
    transition: transform var(--transition-base), visibility 0s linear var(--transition-base);
  }
  .drawer-open .sidebar {
    transform: translateX(0);
    visibility: visible;
    transition: transform var(--transition-base), visibility 0s;
    box-shadow: var(--shadow-lg);
  }
  /* The rail classes are not applied here (the drawer always shows labels), and the collapse
     toggle makes no sense for an off-canvas drawer. */
  .collapse-toggle { display: none; }
  .app-body { margin-left: 0; }

  .drawer-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 36px;
    height: 36px;
    border: 1px solid var(--color-border);
    border-radius: var(--radius-md);
    background: var(--color-surface);
    color: var(--color-text);
    cursor: pointer;
  }
  .drawer-toggle:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
  }

  .sidebar-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.45);
    z-index: var(--z-backdrop);
  }

  /* Wrapped filters can take a large share of a phone screen, so the bar scrolls away with the page.
     The drawer toggle is the first item of the bar, so it is one scroll-to-top away. */
  .topbar {
    position: static;
    align-items: flex-start;
    padding: var(--space-2) var(--space-4);
  }
  .drawer-toggle { margin-top: var(--space-3); }
  .main-content { padding: var(--space-4); }
}

/* ---- Shared surfaces ----
   Cards are flat: 1px border, no shadow, white on the --color-bg page. */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

/* Auto-fit keeps tiles from overflowing: min() lets the column shrink below 220px at 375px. */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5) var(--space-6);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: none;
  min-width: 0;
  transition: border-color var(--transition-base);
}

.stat-card:hover {
  border-color: var(--color-border-strong);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.02em;
  line-height: 1.2;
}

/* Secondary line under a stat value (deltas / status). Status color is added via modifier. */
.stat-sub {
  margin-top: var(--space-1);
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}
.stat-sub.success { color: var(--color-success-text); }
.stat-sub.info { color: var(--color-info-text); }
.stat-sub.warning { color: var(--color-warning-text); }
.stat-sub.danger { color: var(--color-danger-text); }

.stat-card.warning .stat-value { color: var(--color-warning-text); }
.stat-card.success .stat-value { color: var(--color-success-text); }
.stat-card.danger .stat-value { color: var(--color-danger-text); }
.stat-card.info .stat-value { color: var(--color-info-text); }

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-6);
  border: 1px solid var(--color-border);
  box-shadow: none;
  margin-bottom: var(--space-6);
  min-width: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

/* Optional muted meta shown on the right of a card header */
.card-meta {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

/* Table container: scrolls horizontally inside its card on narrow screens. When it is used
   standalone (not inside .card) it gets the same flat card surface. */
.table-container {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-surface-muted);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: var(--weight-semibold);
  /* slate-600: keeps >= 4.5:1 on the muted header background (slate-500 is ~4.3:1 there) */
  color: var(--color-text-subtle);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
  border-bottom: 1px solid var(--color-border);
}

td {
  padding: var(--space-3) var(--space-4);
  height: 48px;
  border-top: 1px solid var(--color-border);
  color: var(--color-text-body);
  font-size: var(--text-sm);
}

thead + tbody tr:first-child td { border-top: none; }

/* Numeric columns: add class="num" to th/td */
th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }

tbody tr {
  transition: background-color var(--transition-fast);
}

tbody tr:hover {
  background: var(--color-surface-muted);
}

/* Pill badges with soft status backgrounds */
.badge {
  display: inline-flex;
  align-items: center;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.025em;
  white-space: nowrap;
}

.badge.success,
.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.info,
.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info-text);
}

.badge.stable {
  background: var(--color-neutral-soft);
  color: var(--color-neutral-text);
}

/* Visible keyboard focus for interactive elements that have no local style */
a:focus-visible,
button:focus-visible,
input:focus-visible,
select:focus-visible,
summary:focus-visible,
[tabindex]:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--color-danger-bg);
  border: 1px solid var(--color-danger-soft);
  color: var(--color-danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-lg);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
