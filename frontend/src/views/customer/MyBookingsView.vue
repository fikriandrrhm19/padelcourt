<script setup>
import { onMounted, ref, watch } from 'vue'
import StatusBadge from '../../components/common/StatusBadge.vue'
import PriceText from '../../components/common/PriceText.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { formatWibDate, formatWibTimeRange } from '../../utils/format'
import { listMyBookings } from '../../services/bookingService'

const statusFilter = ref('')
const bookings = ref([])
const isLoading = ref(true)
const errorMessage = ref('')

async function loadBookings() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const res = await listMyBookings({
      status: statusFilter.value || undefined,
      page: 1,
      page_size: 20,
    })
    bookings.value = Array.isArray(res?.items) ? res.items : []
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar booking Anda.'
  } finally {
    isLoading.value = false
  }
}

watch(statusFilter, loadBookings)
onMounted(loadBookings)
</script>

<template>
  <div class="container page-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Booking Saya</h1>
      <p class="muted-text">Pantau status pengajuan booking, rincian tarif, dan status pembayaran simulasi.</p>
    </header>

    <div class="surface-card filter-row">
      <div class="field filter-field">
        <label for="booking-status-filter">Filter Status</label>
        <select id="booking-status-filter" v-model="statusFilter">
          <option value="">Semua Status</option>
          <option value="pending">Menunggu Konfirmasi</option>
          <option value="confirmed">Dikonfirmasi</option>
          <option value="completed">Selesai</option>
          <option value="rejected">Ditolak</option>
          <option value="cancelled">Dibatalkan</option>
        </select>
      </div>
    </div>

    <LoadingState v-if="isLoading" label="Memuat booking Anda..." />
    <ErrorBanner v-else-if="errorMessage" :message="errorMessage" />
    <EmptyState
      v-else-if="bookings.length === 0"
      title="Tidak ada booking pada status ini"
      description="Ubah filter status atau jelajahi venue padel untuk membuat pengajuan baru."
    >
      <template #action>
        <RouterLink class="btn btn-primary" to="/venues">Jelajahi Venue</RouterLink>
      </template>
    </EmptyState>

    <div v-else class="booking-list">
      <article v-for="booking in bookings" :key="booking.id" class="surface-card booking-item">
        <header class="item-head">
          <div>
            <p class="booking-code">{{ booking.booking_code }}</p>
            <h2 class="booking-venue">Booking Lapangan #{{ booking.court_id }}</h2>
            <p class="muted-text booking-sub">{{ booking.duration_hours }} jam</p>
          </div>
          <div class="badge-group">
            <StatusBadge type="booking" :status="booking.status" />
            <StatusBadge v-if="booking.payment" type="payment" :status="booking.payment.status" />
          </div>
        </header>

        <footer class="item-foot">
          <div class="schedule-info">
            <span>{{ formatWibDate(booking.start_at) }}</span>
            <span class="muted-text">&middot; {{ formatWibTimeRange(booking.start_at, booking.end_at) }}</span>
          </div>
          <div class="right-group">
            <PriceText :amount="booking.total_price" />
            <RouterLink class="btn btn-secondary detail-btn" :to="`/bookings/${booking.id}`">
              Lihat Detail
            </RouterLink>
          </div>
        </footer>
      </article>
    </div>
  </div>
</template>

<style scoped>
.page-stack { display: grid; gap: var(--space-6); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.75rem, 3.5vw, 2.5rem); }
.filter-field { max-width: 280px; }
.booking-list { display: grid; gap: var(--space-4); }
.booking-item { display: grid; gap: var(--space-4); }
.item-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3); }
.booking-code { font-size: 0.78rem; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--color-text-secondary); }
.booking-venue { font-size: 1.1rem; margin-top: 2px; }
.booking-sub { font-size: 0.875rem; }
.badge-group { display: flex; flex-wrap: wrap; gap: var(--space-2); }
.item-foot {
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-concrete);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
}
.schedule-info { font-size: 0.875rem; font-weight: 500; }
.right-group { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3); }
.detail-btn { padding: 0.4rem 0.9rem; font-size: 0.85rem; }
</style>
