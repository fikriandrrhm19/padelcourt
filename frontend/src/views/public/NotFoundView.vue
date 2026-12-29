<template>
  <div class="container not-found">
    <p class="code display-heading">404</p>
    <h1 class="display-heading title">Halaman Tidak Ditemukan</h1>
    <p class="muted-text">Alamat yang Anda buka tidak tersedia di PadelCourt.</p>
    <RouterLink class="btn btn-primary" to="/">Kembali ke Beranda</RouterLink>
  </div>
</template>

<style scoped>
.not-found {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-4);
  padding-block: var(--space-10);
}

.code {
  padding: 0.2rem 0.7rem;
  border-radius: var(--radius-sm);
  background-color: var(--color-accent);
  color: var(--color-ink);
  font-size: 1.5rem;
}

.title {
  font-size: clamp(1.75rem, 4vw, 2.5rem);
}
</style>
