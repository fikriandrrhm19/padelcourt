<script setup>
defineProps({
  message: {
    type: String,
    required: true,
  },
  showRetry: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['retry'])
</script>

<template>
  <div class="error-banner" role="alert">
    <p class="error-text">{{ message }}</p>
    <button v-if="showRetry" class="btn btn-secondary retry-btn" type="button" @click="emit('retry')">
      Coba Lagi
    </button>
  </div>
</template>

<style scoped>
.error-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-error);
  background-color: var(--color-error-bg);
  color: var(--color-error);
}

.error-text {
  font-size: 0.9rem;
  font-weight: 500;
}

.retry-btn {
  padding: 0.4rem 0.9rem;
  font-size: 0.85rem;
}
</style>
