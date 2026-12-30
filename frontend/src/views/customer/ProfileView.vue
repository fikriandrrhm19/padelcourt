<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import { fetchCurrentUser } from '../../services/authService'
import { useAuthStore } from '../../stores/auth'
import { ROLE_LABELS } from '../../utils/labels'

const router = useRouter()
const authStore = useAuthStore()
const isRefreshing = ref(false)
const errorMessage = ref('')

const roleLabel = computed(() => {
  const role = authStore.user?.role
  return role ? ROLE_LABELS[role] || role : '—'
})

async function handleRefresh() {
  errorMessage.value = ''
  isRefreshing.value = true
  try {
    const profile = await fetchCurrentUser()
    authStore.setSession({ accessToken: authStore.token, profile })
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat ulang profil akun.'
  } finally {
    isRefreshing.value = false
  }
}

function handleLogout() {
  authStore.clearSession()
  router.push({ name: 'login' })
}
</script>

<template>
  <div class="container page-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Profil Akun</h1>
      <p class="muted-text">Informasi akun baca-saja dari endpoint <code>/api/auth/me</code>.</p>
    </header>

    <section class="surface-card profile-card" aria-label="Detail profil">
      <ErrorBanner v-if="errorMessage" :message="errorMessage" />

      <dl class="profile-grid">
        <div>
          <dt class="muted-text">Nama Lengkap</dt>
          <dd>{{ authStore.user?.full_name || 'Belum masuk' }}</dd>
        </div>
        <div>
          <dt class="muted-text">Email</dt>
          <dd>{{ authStore.user?.email || '—' }}</dd>
        </div>
        <div>
          <dt class="muted-text">Peran</dt>
          <dd>{{ roleLabel }}</dd>
        </div>
      </dl>

      <div style="display: flex; gap: var(--space-3); margin-top: var(--space-5);">
        <button class="btn btn-secondary" type="button" :disabled="isRefreshing" @click="handleRefresh">
          {{ isRefreshing ? 'Memuat...' : 'Muat Ulang Profil' }}
        </button>
        <button class="btn btn-primary" type="button" @click="handleLogout">
          Keluar
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.page-stack {
  display: grid;
  gap: var(--space-6);
}

.page-heading {
  display: grid;
  gap: var(--space-2);
}

.page-title {
  font-size: clamp(1.75rem, 3.5vw, 2.5rem);
}

.profile-card {
  max-width: 600px;
}

.profile-grid {
  display: grid;
  gap: var(--space-4);
  margin: 0;
}

.profile-grid dt {
  font-size: 0.875rem;
  margin-bottom: var(--space-1);
}

.profile-grid dd {
  margin: 0;
  font-weight: 600;
}
</style>
