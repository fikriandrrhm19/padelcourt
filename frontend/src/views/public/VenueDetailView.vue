<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import CourtCard from '../../components/venue/CourtCard.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { getVenueDetail, listVenueCourts } from '../../services/venueService'

const route = useRoute()

const venue = ref(null)
const courts = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const notFound = ref(false)
const imageFailed = ref(false)

async function loadVenue() {
  isLoading.value = true
  errorMessage.value = ''
  notFound.value = false
  imageFailed.value = false
  try {
    const venueId = Number(route.params.venueId)
    const [venueData, courtData] = await Promise.all([
      getVenueDetail(venueId),
      listVenueCourts(venueId),
    ])
    venue.value = venueData
    courts.value = Array.isArray(courtData) ? courtData : courtData?.items || []
  } catch (err) {
    if (err?.status === 404) {
      notFound.value = true
      venue.value = null
      courts.value = []
    } else {
      errorMessage.value = err?.message || 'Gagal memuat detail venue.'
    }
  } finally {
    isLoading.value = false
  }
}

watch(() => route.params.venueId, loadVenue)
onMounted(loadVenue)
</script>

<template>
  <div class="container page-stack">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <RouterLink to="/venues">&larr; Kembali ke Daftar Venue</RouterLink>
    </nav>

    <LoadingState v-if="isLoading" label="Memuat detail venue..." />
    <ErrorBanner v-else-if="errorMessage" :message="errorMessage" />
    <EmptyState
      v-else-if="notFound || !venue"
      title="Venue tidak ditemukan"
      description="Venue yang diminta tidak tersedia atau sudah tidak aktif."
    >
      <template #action>
        <RouterLink class="btn btn-primary" to="/venues">Lihat Venue Lainnya</RouterLink>
      </template>
    </EmptyState>

    <template v-else>
      <section class="venue-hero surface-card">
        <div class="hero-media">
          <img
            v-if="venue.image_path && !imageFailed"
            :src="venue.image_path"
            :alt="`Lapangan padel di ${venue.name}`"
            class="hero-photo"
            @error="imageFailed = true"
          />
          <div
            v-else
            class="hero-placeholder"
            role="img"
            :aria-label="`Placeholder foto padel ${venue.name}`"
          >
            <span class="placeholder-label">Placeholder Lapangan Padel</span>
            <span class="placeholder-sub muted-text">Dinding kaca, pagar mesh &amp; rumput sintetis padel</span>
          </div>
        </div>

        <div class="hero-info">
          <span class="area-chip">{{ venue.area }}</span>
          <h1 class="display-heading venue-title">{{ venue.name }}</h1>
          <p class="venue-address">{{ venue.address }}</p>
          <p class="muted-text">{{ venue.description }}</p>
        </div>
      </section>

      <section class="courts-section" aria-labelledby="courts-heading">
        <h2 id="courts-heading" class="display-heading section-title">
          Lapangan Aktif ({{ courts.length }})
        </h2>

        <EmptyState
          v-if="courts.length === 0"
          title="Belum ada lapangan aktif"
          description="Saat ini tidak ada lapangan yang tersedia untuk dipesan pada venue ini."
        />

        <div v-else class="courts-grid">
          <CourtCard v-for="court in courts" :key="court.id" :court="court" />
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.page-stack {
  display: grid;
  gap: var(--space-6);
}

.breadcrumb a {
  font-size: 0.9rem;
  font-weight: 500;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.venue-hero {
  display: grid;
  gap: var(--space-6);
  align-items: center;
}

.hero-media {
  aspect-ratio: 16 / 10;
  overflow: hidden;
  border-radius: var(--radius-input);
  background-color: var(--color-ink);
}

.hero-photo {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.hero-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding: var(--space-5);
  text-align: center;
  border-radius: var(--radius-input);
  border: 1px dashed var(--color-ink);
  background-color: var(--color-surface-muted);
}

.placeholder-label {
  font-family: var(--font-display);
  font-size: 1.15rem;
  text-transform: uppercase;
}

.placeholder-sub {
  font-size: 0.8125rem;
}

.hero-info {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.area-chip {
  width: fit-content;
  padding: 0.18rem 0.65rem;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-border);
  font-size: 0.75rem;
  font-weight: 600;
}

.venue-title {
  font-size: clamp(1.75rem, 3.5vw, 2.5rem);
}

.venue-address {
  font-weight: 500;
}

.courts-section {
  display: grid;
  gap: var(--space-4);
}

.section-title {
  font-size: clamp(1.4rem, 2.5vw, 1.9rem);
}

.courts-grid {
  display: grid;
  gap: var(--space-4);
}

@media (min-width: 768px) {
  .venue-hero {
    grid-template-columns: 1fr 1fr;
  }

  .courts-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
