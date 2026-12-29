<script setup>
defineProps({
  message: {
    type: String,
    default:
      'Mode Pratinjau UI — Data yang ditampilkan adalah contoh fiktif untuk pengembangan antarmuka, belum terhubung ke backend PostgreSQL.',
  },
})
</script>

<template>
  <aside class="demo-banner" role="note" aria-label="Pemberitahuan data contoh">
    <span class="demo-tag">Data Contoh</span>
    <p class="demo-copy">{{ message }}</p>
  </aside>
</template>

<style scoped>
.demo-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-warning);
  background-color: var(--color-warning-bg);
  color: var(--color-warning);
}

.demo-tag {
  padding: 0.12rem 0.55rem;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-warning);
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  white-space: nowrap;
}

.demo-copy {
  font-size: 0.875rem;
  line-height: 1.45;
}
</style>
