<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import OccupancyChart from '../../components/manager/OccupancyChart.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import PriceText from '../../components/common/PriceText.vue'
import {
  getDashboardOccupancy,
  getDashboardSummary,
  listManagerVenues,
} from '../../services/managerService'

const venues = ref([])
const selectedVenueId = ref('')
const startDate = ref('')
const endDate = ref('')
const summary = ref(null)
const occupancy = ref(null)
const isLoading = ref(true)
const errorMessage = ref('')

const rangeLabel = computed(() => {
  if (!summary.value) return ''
  return `${summary.value.start_date} s/d ${summary.value.end_date} (WIB)`
})

const chartItems = computed(() => {
  if (!occupancy.value || !Array.isArray(occupancy.value.by_date)) return []
  return occupancy.value.by_date.map((item) => ({
    label: item.date,
    booked_hours: item.booked_hours,
    available_hours: item.available_hours,
    occupancy_pct: item.occupancy_pct,
  }))
})

const occupancyDisplay = computed(() => {
  if (!summary.value || summary.value.occupancy_pct === null) return '—'
  return `${summary.value.occupancy_pct}%`
})

async function loadDashboard() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const query = {
      venue_id: selectedVenueId.value ? Number(selectedVenueId.value) : undefined,
      start_date: startDate.value || undefined,
      end_date: endDate.value || undefined,
    }
    const [sumRes, occRes] = await Promise.all([
      getDashboardSummary(query),
      getDashboardOccupancy(query),
    ])
    summary.value = sumRes
    occupancy.value = occRes
    if (!startDate.value && sumRes?.start_date) startDate.value = sumRes.start_date
    if (!endDate.value && sumRes?.end_date) endDate.value = sumRes.end_date
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat data dashboard pengelola.'
  } finally {
    isLoading.value = false
  }
}

async function initDashboard() {
  try {
    const res = await listManagerVenues()
    venues.value = Array.isArray(res) ? res : []
  } catch {
    venues.value = []
  }
  await loadDashboard()
}

watch([selectedVenueId, startDate, endDate], () => {
  if (summary.value) loadDashboard()
})

onMounted(initDashboard)
</script>

<template>
  <div class="dashboard-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Ringkasan Pengelola</h1>
      <p class="muted-text">
        KPI dan okupansi terbobot dihitung langsung dari PostgreSQL (zona waktu Asia/Jakarta).
      </p>
    </header>

    <form class="surface-card filters" @submit.prevent="loadDashboard">
      <div class="field">
        <label for="dash-venue">Venue</label>
        <select id="dash-venue" v-model="selectedVenueId">
          <option value="">Semua Venue Ditugaskan</option>
          <option v-for="venue in venues" :key="venue.id" :value="String(venue.id)">
            {{ venue.name }}
          </option>
        </select>
      </div>
      <div class="field">
        <label for="dash-start">Tanggal Mulai</label>
        <input id="dash-start" v-model="startDate" type="date" />
      </div>
      <div class="field">
        <label for="dash-end">Tanggal Selesai</label>
        <input id="dash-end" v-model="endDate" type="date" />
      </div>
    </form>

    <LoadingState v-if="isLoading" label="Memuat ringkasan dashboard..." />
    <ErrorBanner v-else-if="errorMessage" :message="errorMessage" />

    <template v-else-if="summary">
      <section class="kpi-grid" aria-label="Ringkasan metrik">
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Menunggu Konfirmasi</p>
          <p class="kpi-value">{{ summary.pending_count }}</p>
        </article>
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Dikonfirmasi</p>
          <p class="kpi-value">{{ summary.confirmed_count }}</p>
        </article>
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Selesai</p>
          <p class="kpi-value">{{ summary.completed_count }}</p>
        </article>
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Okupansi Lapangan Aktif</p>
          <p class="kpi-value">{{ occupancyDisplay }}</p>
          <p class="muted-text kpi-sub">
            {{ summary.booked_hours }} / {{ summary.available_hours }} jam
          </p>
        </article>
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Ditolak / Dibatalkan</p>
          <p class="kpi-value">{{ summary.rejected_count }} / {{ summary.cancelled_count }}</p>
        </article>
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Total Nilai Dikonfirmasi</p>
          <p class="kpi-value"><PriceText :amount="summary.total_confirmed_value" /></p>
        </article>
        <article class="surface-card kpi-card">
          <p class="kpi-label muted-text">Total Pembayaran Tercatat</p>
          <p class="kpi-value"><PriceText :amount="summary.total_amount_paid" /></p>
        </article>
      </section>

      <OccupancyChart
        :items="chartItems"
        title="Okupansi Harian Lapangan Aktif"
        :range-label="rangeLabel"
      />
    </template>
  </div>
</template>

<style scoped>
.dashboard-stack { display: grid; gap: var(--space-6); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.6rem, 3vw, 2.2rem); }
.filters { display: grid; gap: var(--space-4); }
.kpi-grid { display: grid; gap: var(--space-4); }
.kpi-card { display: flex; flex-direction: column; gap: var(--space-2); }
.kpi-label { font-size: 0.875rem; }
.kpi-value { font-size: 1.65rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.kpi-sub { font-size: 0.8125rem; }
@media (min-width: 768px) {
  .filters { grid-template-columns: repeat(3, 1fr); }
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (min-width: 1280px) {
  .kpi-grid { grid-template-columns: repeat(4, 1fr); }
}
</style>
