<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const isSidebarOpen = ref(false)

function closeSidebar() {
  isSidebarOpen.value = false
}

function handleLogout() {
  authStore.clearSession()
  closeSidebar()
  router.push({ name: 'login' })
}
</script>

<template>
  <div class="manager-shell">
    <aside id="manager-sidebar" class="manager-sidebar" :class="{ open: isSidebarOpen }">
      <div class="sidebar-header">
        <RouterLink class="wordmark wordmark-light" to="/manager" @click="closeSidebar">
          <span class="mark">P</span>
          <span>PADELCOURT<span class="wordmark-dot">.</span></span>
        </RouterLink>
        <span class="role-chip">Panel Pengelola</span>
      </div>

      <nav class="sidebar-nav" aria-label="Navigasi pengelola">
        <RouterLink to="/manager" @click="closeSidebar">Ringkasan</RouterLink>
        <RouterLink to="/manager/bookings" @click="closeSidebar">Booking</RouterLink>
        <RouterLink to="/manager/courts" @click="closeSidebar">Lapangan</RouterLink>
        <RouterLink to="/manager/venue" @click="closeSidebar">Detail Venue</RouterLink>
        <RouterLink to="/profile" @click="closeSidebar">Akun</RouterLink>
      </nav>

      <div class="sidebar-footer">
        <RouterLink class="back-link" to="/" @click="closeSidebar">Lihat Halaman Publik</RouterLink>
        <button class="btn btn-secondary logout-btn" type="button" @click="handleLogout">
          Keluar
        </button>
      </div>
    </aside>

    <div class="manager-workspace">
      <header class="manager-topbar">
        <div class="topbar-left">
          <button
            class="btn btn-secondary sidebar-toggle"
            type="button"
            :aria-expanded="isSidebarOpen"
            aria-controls="manager-sidebar"
            @click="isSidebarOpen = !isSidebarOpen"
          >
            {{ isSidebarOpen ? 'Tutup Menu' : 'Menu' }}
          </button>
          <span class="topbar-title">Dashboard Pengelola Venue</span>
        </div>

        <span class="topbar-user muted-text">
          {{ authStore.user?.full_name || 'Akun Pengelola (Belum Masuk)' }}
        </span>
      </header>

      <main class="manager-main">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.manager-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1fr;
  background-color: var(--color-surface-muted);
}

.manager-sidebar {
  display: none;
  flex-direction: column;
  gap: var(--space-6);
  padding: var(--space-5);
  background-color: var(--color-ink);
  color: var(--color-white);
}

.manager-sidebar.open {
  display: flex;
}

.sidebar-header {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.brand-mark {
  font-size: 1.4rem;
  font-weight: 700;
}

.role-chip {
  width: fit-content;
  padding: 0.15rem 0.6rem;
  border-radius: var(--radius-pill);
  background-color: var(--color-accent);
  color: var(--color-ink);
  font-size: 0.75rem;
  font-weight: 700;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.sidebar-nav a {
  padding: 0.6rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.9375rem;
  color: var(--color-concrete);
}

.sidebar-nav a.router-link-exact-active {
  background-color: var(--color-accent);
  color: var(--color-ink);
  font-weight: 600;
}

.sidebar-footer {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding-top: var(--space-4);
  border-top: 1px solid #2b2b2b;
}

.back-link {
  font-size: 0.875rem;
  color: var(--color-concrete);
  text-decoration: underline;
  text-underline-offset: 4px;
}

.logout-btn {
  width: 100%;
}

.manager-workspace {
  display: grid;
  grid-template-rows: auto 1fr;
  min-width: 0;
}

.manager-topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: var(--header-height);
  padding: var(--space-3) var(--space-4);
  background-color: var(--color-white);
  border-bottom: 1px solid var(--color-border);
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.sidebar-toggle {
  padding: 0.4rem 0.85rem;
  font-size: 0.875rem;
}

.topbar-title {
  font-weight: 600;
}

.topbar-user {
  font-size: 0.875rem;
}

.manager-main {
  padding: var(--space-5) var(--space-4);
  min-width: 0;
}

@media (min-width: 768px) {
  .manager-shell {
    grid-template-columns: var(--sidebar-width) 1fr;
  }

  .manager-sidebar {
    display: flex;
  }

  .sidebar-toggle {
    display: none;
  }

  .manager-topbar {
    padding-inline: var(--space-6);
  }

  .manager-main {
    padding: var(--space-6);
  }
}

@media (min-width: 1280px) {
  .manager-main {
    padding: var(--space-8);
  }
}
</style>
