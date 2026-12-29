<script setup>
defineProps({
  title: {
    type: String,
    required: true,
  },
  description: {
    type: String,
    default: '',
  },
})
</script>

<template>
  <section class="empty-state surface-card">
    <h2 class="empty-title">{{ title }}</h2>
    <p v-if="description" class="muted-text empty-desc">{{ description }}</p>
    <div v-if="$slots.action" class="empty-action">
      <slot name="action" />
    </div>
  </section>
</template>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-3);
  background-color: var(--color-surface-muted);
  border-style: dashed;
}

.empty-title {
  font-size: 1.125rem;
}

.empty-desc {
  max-width: 58ch;
  font-size: 0.9375rem;
}

.empty-action {
  margin-top: var(--space-2);
}
</style>
