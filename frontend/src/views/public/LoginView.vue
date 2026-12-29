<script setup>
import { ref } from 'vue'

const email = ref('')
const password = ref('')
const formNotice = ref('')

function handleSubmit() {
  formNotice.value = 'Autentikasi backend belum aktif pada fondasi frontend ini (Phase 3 & Phase 6).'
}
</script>

<template>
  <div class="container auth-wrapper">
    <section class="surface-card auth-card" aria-labelledby="login-heading">
      <header class="auth-header">
        <h1 id="login-heading" class="display-heading auth-title">Masuk</h1>
        <p class="muted-text">Masuk sebagai pelanggan atau pengelola venue padel.</p>
      </header>

      <form class="auth-form" @submit.prevent="handleSubmit">
        <div class="field">
          <label for="login-email">Email</label>
          <input
            id="login-email"
            v-model="email"
            type="email"
            autocomplete="email"
            required
            placeholder="nama@contoh.id"
          />
        </div>

        <div class="field">
          <label for="login-password">Kata Sandi</label>
          <input
            id="login-password"
            v-model="password"
            type="password"
            autocomplete="current-password"
            required
            placeholder="Masukkan kata sandi"
          />
        </div>

        <p v-if="formNotice" class="info-banner" role="status">{{ formNotice }}</p>

        <button class="btn btn-primary submit-btn" type="submit">Masuk</button>
      </form>

      <p class="auth-footer muted-text">
        Belum punya akun pelanggan?
        <RouterLink class="text-link" to="/register">Daftar di sini</RouterLink>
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
