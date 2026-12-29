<script setup>
import EmptyState from '../../components/common/EmptyState.vue'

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
  <div class="section-stack">
    <h1 class="display-heading page-title">{{ title }}</h1>
    <EmptyState :title="`${title} belum terhubung ke API`" :description="description" />
  </div>
</template>

<style scoped>
.section-stack {
  display: grid;
  gap: var(--space-5);
}

.page-title {
  font-size: clamp(1.6rem, 3vw, 2.2rem);
}
</style>
