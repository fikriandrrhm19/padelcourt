<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import VenueCard from '../../components/venue/VenueCard.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { listVenues } from '../../services/venueService'
import { useRoute } from 'vue-router'

const route = useRoute()
const searchQuery = ref(typeof route.query.area === 'string' ? route.query.area : '')
const sortBy = ref('name_asc')
const rawVenues = ref([])
const isLoading = ref(true)
const errorMessage = ref('')

let searchTimer = null

const venues = computed(() => {
  return [...rawVenues.value].sort((a, b) => {
    if (sortBy.value === 'price_asc') {
      return Number(a.starting_rate || 0) - Number(b.starting_rate || 0)
    }
    if (sortBy.value === 'price_desc') {
      return Number(b.starting_rate || 0) - Number(a.starting_rate || 0)
    }
    return String(a.name || '').localeCompare(String(b.name || ''), 'id')
  })
})

async function loadVenues() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const res = await listVenues({
      search: searchQuery.value.trim() || undefined,
      limit: 20,
      offset: 0,
    })
    rawVenues.value = Array.isArray(res) ? res : []
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar venue.'
  } finally {
    isLoading.value = false
  }
}

watch(searchQuery, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadVenues, 250)
})

// Sync search field with homepage quick-search URL parameters.
watch(
  () => route.query.area,
  (area) => {
    searchQuery.value = typeof area === 'string' ? area : ''
  },
)

onMounted(loadVenues)
</script>

<template>
  <div class="container page-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Jelajahi Venue Padel</h1>
      <p class="muted-text">
        Cari venue padel aktif berdasarkan nama atau area, lalu pilih lapangan untuk melihat jadwal.
      </p>
    </header>

    <form class="surface-card filter-bar" @submit.prevent="loadVenues">
      <div class="field">
        <label for="venue-search">Cari Venue atau Area</label>
        <input
          id="venue-search"
          v-model="searchQuery"
          type="search"
          placeholder="Contoh: Kemang, Senayan, Kelapa Gading"
        />
      </div>

      <div class="field">
        <label for="venue-sort">Urutkan</label>
        <select id="venue-sort" v-model="sortBy">
          <option value="name_asc">Nama (A-Z)</option>
          <option value="price_asc">Harga Terendah</option>
          <option value="price_desc">Harga Tertinggi</option>
        </select>
      </div>
    </form>

    <LoadingState v-if="isLoading" label="Memuat daftar venue..." />
    <ErrorBanner v-else-if="errorMessage" :message="errorMessage" />
    <EmptyState
      v-else-if="venues.length === 0"
      title="Venue tidak ditemukan"
      description="Tidak ada venue aktif yang cocok dengan kata kunci pencarian Anda."
    >
      <template #action>
        <button class="btn btn-secondary" type="button" @click="searchQuery = ''">
          Reset Pencarian
        </button>
      </template>
    </EmptyState>

    <div v-else class="venue-grid">
      <VenueCard v-for="venue in venues" :key="venue.id" :venue="venue" />
    </div>
  </div>
</template>

<style scoped>
.page-stack { display: grid; gap: var(--space-6); }
.page-heading { display: flex; flex-direction: column; gap: var(--space-2); }
.page-title { font-size: clamp(1.75rem, 3.5vw, 2.6rem); }
.filter-bar { display: grid; gap: var(--space-4); }
.venue-grid { display: grid; gap: var(--space-4); }
@media (min-width: 768px) {
  .filter-bar { grid-template-columns: 2fr 1fr; }
  .venue-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (min-width: 1280px) {
  .venue-grid { grid-template-columns: repeat(3, 1fr); }
}
</style>
