<script setup>
import { computed, ref } from 'vue'
import VenueCard from '../../components/venue/VenueCard.vue'
import DemoNoticeBanner from '../../components/common/DemoNoticeBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { DEMO_VENUES } from '../../data/demoFixtures'

const searchQuery = ref('')
const sortBy = ref('name_asc')

const filteredVenues = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  const matches = DEMO_VENUES.filter((venue) => {
    if (!q) return true
    return (
      venue.name.toLowerCase().includes(q) ||
      venue.area.toLowerCase().includes(q) ||
      venue.address.toLowerCase().includes(q)
    )
  })

  return [...matches].sort((a, b) => {
    if (sortBy.value === 'price_asc') return a.starting_rate - b.starting_rate
    if (sortBy.value === 'price_desc') return b.starting_rate - a.starting_rate
    return a.name.localeCompare(b.name, 'id')
  })
})
</script>

<template>
  <div class="container page-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Jelajahi Venue Padel</h1>
      <p class="muted-text">
        Cari venue padel aktif berdasarkan nama atau area, lalu pilih lapangan untuk melihat jadwal.
      </p>
    </header>

    <DemoNoticeBanner />

    <form class="surface-card filter-bar" @submit.prevent>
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
          <option value="name_asc">Nama (A–Z)</option>
          <option value="price_asc">Harga Terendah</option>
          <option value="price_desc">Harga Tertinggi</option>
        </select>
      </div>
    </form>

    <EmptyState
      v-if="filteredVenues.length === 0"
      title="Venue tidak ditemukan"
      description="Tidak ada data contoh venue yang cocok dengan kata kunci pencarian Anda."
    >
      <template #action>
        <button class="btn btn-secondary" type="button" @click="searchQuery = ''">
          Reset Pencarian
        </button>
      </template>
    </EmptyState>

    <div v-else class="venue-grid">
      <VenueCard v-for="venue in filteredVenues" :key="venue.id" :venue="venue" />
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
