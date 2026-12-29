<script setup>
import { ref } from 'vue'

const fullName = ref('')
const email = ref('')
const password = ref('')
const formNotice = ref('')

function handleSubmit() {
  formNotice.value = 'Pendaftaran backend belum aktif pada fondasi frontend ini (Phase 3 & Phase 6).'
}
</script>

<template>
  <div class="container auth-wrapper">
    <section class="surface-card auth-card" aria-labelledby="register-heading">
      <header class="auth-header">
        <h1 id="register-heading" class="display-heading auth-title">Daftar Akun</h1>
        <p class="muted-text">
          Pendaftaran publik membuat akun pelanggan. Akun pengelola venue disediakan terpisah.
        </p>
      </header>

      <form class="auth-form" @submit.prevent="handleSubmit">
        <div class="field">
          <label for="register-name">Nama Lengkap</label>
          <input
            id="register-name"
            v-model="fullName"
            type="text"
            autocomplete="name"
            required
            placeholder="Nama lengkap Anda"
          />
        </div>

        <div class="field">
          <label for="register-email">Email</label>
          <input
            id="register-email"
            v-model="email"
            type="email"
            autocomplete="email"
            required
            placeholder="nama@contoh.id"
          />
        </div>

        <div class="field">
          <label for="register-password">Kata Sandi</label>
          <input
            id="register-password"
            v-model="password"
            type="password"
            autocomplete="new-password"
            minlength="8"
            required
            placeholder="Minimal 8 karakter"
          />
        </div>

        <p v-if="formNotice" class="info-banner" role="status">{{ formNotice }}</p>

        <button class="btn btn-primary submit-btn" type="submit">Buat Akun</button>
      </form>

      <p class="auth-footer muted-text">
        Sudah memiliki akun?
        <RouterLink class="text-link" to="/login">Masuk</RouterLink>
      </p>
    </section>
  </div>
</template>

<style scoped>
.auth-wrapper {
  display: grid;
  place-items: center;
  padding-block: var(--space-4);
}

.auth-card {
  width: 100%;
  max-width: 440px;
  display: grid;
  gap: var(--space-5);
}

.auth-header {
  display: grid;
  gap: var(--space-2);
}

.auth-title {
  font-size: 2rem;
}

.auth-form {
  display: grid;
  gap: var(--space-4);
}

.info-banner {
  padding: var(--space-3);
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-info);
  background-color: var(--color-info-bg);
  color: var(--color-info);
  font-size: 0.875rem;
}

.submit-btn {
  width: 100%;
}

.auth-footer {
  font-size: 0.875rem;
  text-align: center;
}

.text-link {
  color: var(--color-ink);
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 4px;
}
</style>
