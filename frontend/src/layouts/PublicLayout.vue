<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const isMenuOpen = ref(false)

function closeMenu() {
  isMenuOpen.value = false
}

function handleLogout() {
  authStore.clearSession()
  closeMenu()
  router.push({ name: 'login' })
}
</script>

<template>
  <div class="public-shell">
    <header class="site-header">
      <div class="container header-inner">
        <RouterLink class="wordmark" to="/" @click="closeMenu">
          <span class="mark">P</span>
          <span>PADELCOURT<span class="wordmark-dot">.</span></span>
        </RouterLink>

        <button
          class="menu-toggle btn btn-secondary"
          type="button"
          :aria-expanded="isMenuOpen"
          aria-controls="public-nav"
          @click="isMenuOpen = !isMenuOpen"
        >
          {{ isMenuOpen ? 'Tutup' : 'Menu' }}
        </button>

        <nav id="public-nav" class="site-nav" :class="{ open: isMenuOpen }" aria-label="Navigasi utama">
          <RouterLink to="/" @click="closeMenu">Beranda</RouterLink>
          <RouterLink to="/venues" @click="closeMenu">Jelajahi Venue</RouterLink>

          <template v-if="authStore.isAuthenticated">
            <RouterLink v-if="authStore.isCustomer" to="/bookings" @click="closeMenu">
              Booking Saya
            </RouterLink>
            <RouterLink v-if="authStore.isManager" to="/manager" @click="closeMenu">
              Dashboard Pengelola
            </RouterLink>
            <RouterLink to="/profile" @click="closeMenu">Profil</RouterLink>
            <button class="btn btn-secondary nav-action" type="button" @click="handleLogout">
              Keluar
            </button>
          </template>

          <template v-else>
            <RouterLink to="/login" @click="closeMenu">Masuk</RouterLink>
            <RouterLink class="btn btn-primary nav-action" to="/register" @click="closeMenu">
              Daftar
            </RouterLink>
          </template>
        </nav>
      </div>
    </header>

    <main class="site-main">
      <slot />
    </main>

    <footer class="site-footer">
      <div class="container footer-inner">
        <div>
          <p class="brand-mark display-heading">PadelCourt</p>
          <p class="muted-text footer-note">
            Aplikasi tugas kuliah Web Application Development - khusus pemesanan lapangan padel.
            Pembayaran pada versi ini bersifat simulasi manual.
          </p>
        </div>
        <nav class="footer-links" aria-label="Tautan footer">
          <RouterLink to="/">Beranda</RouterLink>
          <RouterLink to="/venues">Jelajahi Venue</RouterLink>
          <RouterLink to="/login">Masuk</RouterLink>
        </nav>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.public-shell {
  min-height: 100vh;
  display: grid;
  grid-template-rows: auto 1fr auto;
}

.site-header {
  position: sticky;
  top: 0;
  z-index: 20;
  background-color: var(--color-white);
  border-bottom: 1px solid var(--color-border);
}

.header-inner {
  min-height: var(--header-height);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding-block: var(--space-2);
}

.brand-mark {
  font-size: 1.4rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.menu-toggle {
  padding: 0.45rem 0.9rem;
  font-size: 0.875rem;
}

.site-nav {
  display: none;
  width: 100%;
  flex-direction: column;
  gap: var(--space-3);
  padding-block: var(--space-3) var(--space-2);
  border-top: 1px solid var(--color-concrete);
}

.site-nav.open {
  display: flex;
}

.site-nav a {
  font-size: 0.9375rem;
  font-weight: 500;
}

.site-nav a.router-link-exact-active {
  text-decoration: underline;
  text-underline-offset: 6px;
}

.nav-action {
  width: fit-content;
}

.site-main {
  padding-block: var(--space-6);
}

.site-footer {
  border-top: 1px solid var(--color-border);
  background-color: var(--color-surface-muted);
  padding-block: var(--space-8);
}

.footer-inner {
  display: grid;
  gap: var(--space-6);
}

.footer-note {
  margin-top: var(--space-2);
  max-width: 52ch;
  font-size: 0.875rem;
}

.footer-links {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-4);
  font-size: 0.875rem;
  font-weight: 500;
}

@media (min-width: 768px) {
  .menu-toggle {
    display: none;
  }

  .site-nav {
    display: flex;
    width: auto;
    flex-direction: row;
    align-items: center;
    gap: var(--space-5);
    padding-block: 0;
    border-top: 0;
  }

  .footer-inner {
    grid-template-columns: 1fr auto;
    align-items: end;
  }
}

@media (min-width: 1280px) {
  .site-main {
    padding-block: var(--space-10);
  }
}
</style>
