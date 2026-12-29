<script setup>
import PriceText from '../common/PriceText.vue'
import { DAY_TYPE_LABELS } from '../../utils/labels'

defineProps({
  court: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <article class="court-card surface-card">
    <header class="court-header">
      <div>
        <h3 class="court-name">{{ court.name }}</h3>
        <p v-if="court.description" class="muted-text court-desc">{{ court.description }}</p>
      </div>
      <span class="active-pill" :class="court.is_active ? 'is-active' : 'is-inactive'">
        {{ court.is_active ? 'Aktif' : 'Nonaktif' }}
      </span>
    </header>

    <dl class="rate-grid">
      <div class="rate-box">
        <dt class="muted-text">{{ DAY_TYPE_LABELS.weekday }}</dt>
        <dd><PriceText :amount="court.pricing?.weekday" suffix="/ jam" /></dd>
      </div>
      <div class="rate-box">
        <dt class="muted-text">{{ DAY_TYPE_LABELS.weekend }}</dt>
        <dd><PriceText :amount="court.pricing?.weekend" suffix="/ jam" /></dd>
      </div>
    </dl>

    <div class="court-actions">
      <RouterLink
        v-if="court.is_active"
        class="btn btn-primary"
        :to="`/courts/${court.id}/book`"
      >
        Pilih Jadwal
      </RouterLink>
      <button v-else class="btn btn-secondary" type="button" disabled>
        Tidak Tersedia
      </button>
    </div>
  </article>
</template>

<style scoped>
.court-card {
  display: grid;
  gap: var(--space-4);
}

.court-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-3);
}

.court-name {
  font-size: 1.125rem;
}

.court-desc {
  margin-top: var(--space-1);
  font-size: 0.875rem;
}

.active-pill {
  padding: 0.2rem 0.65rem;
  border-radius: var(--radius-pill);
  border: 1px solid currentColor;
  font-size: 0.75rem;
  font-weight: 600;
}

.is-active {
  color: var(--color-success);
  background-color: var(--color-success-bg);
}

.is-inactive {
  color: var(--color-text-secondary);
  background-color: var(--color-surface-muted);
}

.rate-grid {
  display: grid;
  gap: var(--space-3);
  margin: 0;
}

.rate-box {
  padding: var(--space-3);
  border-radius: var(--radius-input);
  background-color: var(--color-surface-muted);
}

.rate-box dt {
  font-size: 0.75rem;
  margin-bottom: var(--space-1);
}

.rate-box dd {
  margin: 0;
}

.court-actions {
  display: flex;
  justify-content: flex-end;
}

@media (min-width: 768px) {
  .rate-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
