<script setup>
import { computed } from 'vue'
import { getBookingStatusMeta, getPaymentStatusMeta } from '../../utils/labels'

const props = defineProps({
  type: {
    type: String,
    default: 'booking',
    validator: (value) => ['booking', 'payment'].includes(value),
  },
  status: {
    type: String,
    required: true,
  },
})

const meta = computed(() => {
  return props.type === 'payment'
    ? getPaymentStatusMeta(props.status)
    : getBookingStatusMeta(props.status)
})
</script>

<template>
  <span class="status-badge" :class="`tone-${meta.tone}`">
    {{ meta.label }}
  </span>
</template>

<style scoped>
.status-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.7rem;
  border-radius: var(--radius-pill);
  border: 1px solid currentColor;
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
}

.tone-success {
  color: var(--color-success);
  background-color: var(--color-success-bg);
}

.tone-warning {
  color: var(--color-warning);
  background-color: var(--color-warning-bg);
}

.tone-error {
  color: var(--color-error);
  background-color: var(--color-error-bg);
}

.tone-info {
  color: var(--color-info);
  background-color: var(--color-info-bg);
}

.tone-neutral {
  color: var(--color-text-secondary);
  background-color: var(--color-surface-muted);
}
</style>
