<script setup>
import { computed } from 'vue'
import { useAuthStore } from '../../stores/auth'
import { ROLE_LABELS } from '../../utils/labels'

const authStore = useAuthStore()

const roleLabel = computed(() => {
  const role = authStore.user?.role
  return role ? ROLE_LABELS[role] || role : '—'
})
</script>

<template>
  <div class="container page-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Profil Akun</h1>
      <p class="muted-text">Informasi akun baca-saja dari endpoint <code>/api/auth/me</code>.</p>
    </header>

    <section class="surface-card profile-card" aria-label="Detail profil">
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
