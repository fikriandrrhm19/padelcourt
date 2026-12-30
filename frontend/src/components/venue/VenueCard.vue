<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PriceText from '../common/PriceText.vue'

const route = useRoute()

const props = defineProps({
  venue: {
    type: Object,
    required: true,
  },
})

const imageFailed = ref(false)
watch(
  () => props.venue.image_path,
  () => {
    imageFailed.value = false
  },
)
</script>

<template>
  <article class="venue-card">
    <RouterLink
      :to="{ path: `/venues/${venue.id}`, query: route.query }"
      class="venue-photo-wrap"
      :aria-label="`Lihat detail ${venue.name}`"
    >
      <img
        v-if="venue.image_path && !imageFailed"
        :src="venue.image_path"
        :alt="`Lapangan padel di ${venue.name}`"
        class="venue-photo"
        loading="lazy"
        @error="imageFailed = true"
      />
      <div v-else class="padel-court-graphic" aria-hidden="true">
        <span class="court-label">PADEL COURT</span>
      </div>
      <span class="photo-tag">{{ venue.area }}</span>
      <span class="photo-arrow" aria-hidden="true">&#8599;</span>
    </RouterLink>

    <div class="venue-card-body">
      <div class="venue-card-title-row">
        <h3 class="display-heading venue-name">{{ venue.name }}</h3>
      </div>
      <p class="venue-location muted-text">{{ venue.address }}</p>

      <div class="venue-card-bottom">
        <div class="price-block">
          <PriceText :amount="venue.starting_rate" suffix="/ jam" />
        </div>
        <span class="court-count">{{ venue.active_court_count }} lapangan</span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.venue-card {
  display: flex;
  flex-direction: column;
  background-color: var(--color-white);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
  overflow: hidden;
  transition: border-color 150ms ease, transform 150ms ease;
}

.venue-card:hover {
  border-color: var(--color-ink);
  transform: translateY(-2px);
}

.venue-photo-wrap {
  position: relative;
  display: block;
  aspect-ratio: 16 / 10;
  overflow: hidden;
  background-color: var(--color-ink);
}

.venue-photo {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 220ms ease;
}

.venue-card:hover .venue-photo {
  transform: scale(1.03);
}

.padel-court-graphic {
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  background-image:
    linear-gradient(to right, rgba(212, 248, 61, 0.14) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(212, 248, 61, 0.14) 1px, transparent 1px),
    radial-gradient(circle at 80% 25%, rgba(212, 248, 61, 0.22), transparent 55%);
  background-size: 32px 32px, 32px 32px, 100% 100%;
}

.court-label {
  font-family: var(--font-display);
  font-size: 0.9rem;
  font-weight: 700;
  letter-spacing: 0.22em;
  color: rgba(255, 255, 255, 0.45);
  border: 1px solid rgba(255, 255, 255, 0.2);
  padding: 0.35rem 0.85rem;
}

.photo-tag {
  position: absolute;
  top: 0.85rem;
  left: 0.85rem;
  padding: 0.28rem 0.65rem;
  border-radius: var(--radius-sm);
  background-color: var(--color-white);
  color: var(--color-ink);
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.photo-arrow {
  position: absolute;
  top: 0.85rem;
  right: 0.85rem;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background-color: var(--color-accent);
  color: var(--color-ink);
  font-weight: 700;
  font-size: 0.95rem;
}

.venue-card-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-5);
  flex: 1;
}

.venue-card-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
}

.venue-name {
  font-size: 1.35rem;
  line-height: 1.15;
}

.venue-location {
  font-size: 0.875rem;
}

.venue-card-bottom {
  margin-top: auto;
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-concrete);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}

.court-count {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--color-text-secondary);
}
</style>
