<template>
  <div class="language-switcher" @focusout="handleFocusOut">
    <button
      class="language-button"
      type="button"
      aria-haspopup="true"
      :aria-expanded="isDropdownOpen ? 'true' : 'false'"
      :aria-label="localeName"
      @click="toggleDropdown"
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 20 20"
        fill="none"
        class="globe-icon"
      >
        <circle cx="10" cy="10" r="7.5" stroke="currentColor" stroke-width="1.5"/>
        <path d="M3 10H17" stroke="currentColor" stroke-width="1.5"/>
        <path d="M10 3C10 3 7.5 5.5 7.5 10C7.5 14.5 10 17 10 17" stroke="currentColor" stroke-width="1.5"/>
        <path d="M10 3C10 3 12.5 5.5 12.5 10C12.5 14.5 10 17 10 17" stroke="currentColor" stroke-width="1.5"/>
      </svg>
      <span class="language-label">{{ localeName }}</span>
      <svg
        class="chevron"
        :class="{ 'chevron-open': isDropdownOpen }"
        width="16"
        height="16"
        viewBox="0 0 16 16"
        fill="none"
      >
        <path d="M4 6L8 10L12 6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
      </svg>
    </button>

    <div v-if="isDropdownOpen" class="dropdown-menu">
      <button
        v-for="locale in availableLocales"
        :key="locale"
        class="dropdown-item"
        :class="{ active: currentLocale === locale }"
        @mousedown.prevent="selectLanguage(locale)"
        @keydown.enter.prevent="selectLanguage(locale)"
        @keydown.space.prevent="selectLanguage(locale)"
      >
        <span class="language-name">{{ getLanguageName(locale) }}</span>
        <svg
          v-if="currentLocale === locale"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          class="check-icon"
        >
          <path d="M4 9L7.5 12.5L14 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from '../composables/useI18n'

const { currentLocale, setLocale, availableLocales, localeName } = useI18n()

const isDropdownOpen = ref(false)

const languageNames = {
  en: 'English',
  ja: '日本語'
}

const getLanguageName = (locale) => {
  return languageNames[locale] || locale
}

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value
}

const handleFocusOut = (e) => {
  // Keyboard users tab from the trigger into the menu items; that must not close the menu.
  // Only close when focus leaves the whole component.
  if (e.relatedTarget && e.currentTarget.contains(e.relatedTarget)) return
  // Delay to allow mousedown events on dropdown items to fire first
  setTimeout(() => {
    isDropdownOpen.value = false
  }, 200)
}

const selectLanguage = (locale) => {
  setLocale(locale)
  isDropdownOpen.value = false
}
</script>

<style scoped>
.language-switcher {
  position: relative;
}

/* Trigger sits on the dark sidebar, so it is styled for dark backgrounds. */
.language-button {
  width: 100%;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  background: transparent;
  border: 1px solid var(--sidebar-border);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: background var(--transition-fast);
  font-family: inherit;
  font-size: var(--text-sm);
  color: var(--sidebar-text);
}

.language-button:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.language-button:focus-visible {
  outline: none;
  box-shadow: 0 0 0 2px var(--sidebar-accent);
}

.globe-icon {
  flex-shrink: 0;
}

.language-label {
  flex: 1;
  text-align: left;
  font-weight: var(--weight-medium);
}

.chevron {
  flex-shrink: 0;
  transition: transform var(--transition-base);
  /* Menu opens upward, so the chevron points up when closed and flips when open. */
  transform: rotate(180deg);
}

.chevron-open {
  transform: rotate(0deg);
}

.dropdown-menu {
  position: absolute;
  /* Trigger lives at the bottom of the sidebar: open upward so the menu stays on screen. */
  bottom: calc(100% + var(--space-2));
  left: 0;
  min-width: 160px;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
  z-index: var(--z-dropdown);
  overflow: hidden;
}

.dropdown-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  background: none;
  border: none;
  text-align: left;
  cursor: pointer;
  transition: background 0.15s ease;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  color: #334155;
}

.dropdown-item:hover {
  background: #f8fafc;
}

.dropdown-item.active {
  background: #eff6ff;
  color: #2563eb;
}

.language-name {
  flex: 1;
}

.check-icon {
  color: #2563eb;
  flex-shrink: 0;
}

/* Collapsed sidebar rail (user toggle or tablet default): hide text, keep the aria-label on the
   button, and open the menu to the right of the rail. The class lives on App's shell. Do NOT wrap it in :global(): Vue's scoped compiler drops everything after :global(...), which turned these rules into ".sidebar-collapsed { display: none }" and blanked the app. Scoped CSS only attributes the last compound, so the ancestor class still matches.
   Not applied below 768px, where the drawer shows full labels. */
.sidebar-collapsed .language-button {
  justify-content: center;
  padding: 0;
  border-color: transparent;
}
.sidebar-collapsed .language-label,
.sidebar-collapsed .chevron {
  display: none;
}
.sidebar-collapsed .dropdown-menu {
  /* clear the footer padding and the rail edge; the sidebar has no overflow clipping */
  left: calc(100% + var(--space-3) + var(--space-2));
  bottom: 0;
}
</style>
