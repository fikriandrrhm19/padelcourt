<script setup>
import PriceText from '../common/PriceText.vue'

defineProps({
  venue: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <article class="venue-card surface-card">
    <div class="venue-thumb" role="img" :aria-label="`Placeholder foto lapangan padel ${venue.name}`">
      <span class="thumb-label">Placeholder Lapangan Padel</span>
    </div>

    <div class="venue-body">
      <div class="venue-meta-row">
        <span class="area-chip">{{ venue.area }}</span>
        <span class="court-count muted-text">{{ venue.active_court_count }} lapangan aktif</span>
      </div>

      <h3 class="venue-name">{{ venue.name }}</h3>
      <p class="venue-address muted-text">{{ venue.address }}</p>

      <div class="venue-footer">
        <div class="price-block">
          <span class="price-caption muted-text">Mulai dari</span>
          <PriceText :amount="venue.starting_rate" suffix="/ jam" />
        </div>
        <RouterLink class="btn btn-primary detail-btn" :to="`/venues/${venue.id}`">
          Lihat Detail
        </RouterLink>
      </div>
    </div>
  </article>
</template>

<style scoped>
.venue-card {
  display: grid;
  gap: var(--space-4);
  padding: 0;
  overflow: hidden;
}

.venue-thumb {
  aspect-ratio: 16 / 10;
  display: grid;
  place-items: center;
  padding: var(--space-4);
  text-align: center;
  background-color: var(--color-surface-muted);
  border-bottom: 1px dashed var(--color-border);
}

.thumb-label {
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  color: var(--color-text-secondary);
}

.venue-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: 0 var(--space-5) var(--space-5);
}

.venue-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}

.area-chip {
  padding: 0.18rem 0.6rem;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-border);
  font-size: 0.75rem;
  font-weight: 600;
}

.court-count {
  font-size: 0.8125rem;
}

.venue-name {
  font-size: 1.125rem;
  line-height: 1.3;
}

.venue-address {
  font-size: 0.875rem;
}

.venue-footer {
  margin-top: auto;
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-concrete);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.price-block {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.price-caption {
  font-size: 0.75rem;
}

.detail-btn {
  padding: 0.5rem 1rem;
  font-size: 0.875rem;
}
</style>
