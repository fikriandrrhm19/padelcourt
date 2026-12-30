<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import StatusBadge from '../../components/common/StatusBadge.vue'
import PriceText from '../../components/common/PriceText.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import ConfirmDialog from '../../components/common/ConfirmDialog.vue'
import { formatWibDate, formatWibTimeRange } from '../../utils/format'
import { useAuthStore } from '../../stores/auth'
import { cancelBooking, getBookingDetail } from '../../services/bookingService'

const route = useRoute()
const authStore = useAuthStore()

const booking = ref(null)
const isLoading = ref(true)
const isCancelling = ref(false)
const notFound = ref(false)
const errorMessage = ref('')
const cancelDialogOpen = ref(false)
const notice = ref('')

async function loadBooking() {
  isLoading.value = true
  errorMessage.value = ''
  notFound.value = false
  try {
    booking.value = await getBookingDetail(Number(route.params.bookingId))
  } catch (err) {
    if (err?.status === 404) {
      notFound.value = true
      booking.value = null
    } else {
      errorMessage.value = err?.message || 'Gagal memuat detail booking.'
    }
  } finally {
    isLoading.value = false
  }
}

async function confirmCancel(note) {
  if (!booking.value) return
  cancelDialogOpen.value = false
  isCancelling.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    booking.value = await cancelBooking(booking.value.id, note || null)
    notice.value = 'Booking berhasil dibatalkan.'
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal membatalkan booking.'
  } finally {
    isCancelling.value = false
  }
}

watch(() => route.params.bookingId, loadBooking)
onMounted(loadBooking)
</script>

<template>
  <div class="container page-stack">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <RouterLink to="/bookings">&larr; Kembali ke Booking Saya</RouterLink>
    </nav>

    <LoadingState v-if="isLoading" label="Memuat detail booking..." />
    <ErrorBanner v-else-if="errorMessage && !booking" :message="errorMessage" />
    <EmptyState
      v-else-if="notFound || !booking"
      title="Booking tidak ditemukan"
      description="Booking dengan ID tersebut tidak tersedia."
    >
      <template #action>
        <RouterLink class="btn btn-primary" to="/bookings">Kembali ke Daftar Booking</RouterLink>
      </template>
    </EmptyState>

    <template v-else>
      <header class="detail-header">
        <div>
          <p class="muted-text code-label">Kode Booking</p>
          <h1 class="display-heading page-title">{{ booking.booking_code }}</h1>
        </div>
        <div class="badge-group">
          <StatusBadge type="booking" :status="booking.status" />
          <StatusBadge v-if="booking.payment" type="payment" :status="booking.payment.status" />
        </div>
      </header>

      <ErrorBanner v-if="errorMessage" :message="errorMessage" />
      <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

      <div class="detail-grid">
        <section class="surface-card info-card">
          <h2 class="card-heading">Detail Jadwal &amp; Snapshot Harga</h2>
          <dl class="kv-grid">
            <div><dt class="muted-text">ID Lapangan</dt><dd>#{{ booking.court_id }}</dd></div>
            <div><dt class="muted-text">Durasi</dt><dd>{{ booking.duration_hours }} jam</dd></div>
            <div><dt class="muted-text">Tanggal</dt><dd>{{ formatWibDate(booking.start_at) }}</dd></div>
            <div><dt class="muted-text">Waktu</dt><dd>{{ formatWibTimeRange(booking.start_at, booking.end_at) }}</dd></div>
            <div><dt class="muted-text">Tarif / Jam</dt><dd><PriceText :amount="booking.hourly_rate_snapshot" /></dd></div>
            <div><dt class="muted-text">Total Tagihan</dt><dd><PriceText :amount="booking.total_price" /></dd></div>
            <div v-if="booking.cancellation_note">
              <dt class="muted-text">Catatan Pembatalan</dt>
              <dd>{{ booking.cancellation_note }}</dd>
            </div>
          </dl>

          <div v-if="authStore.isCustomer && booking.status === 'pending'" class="action-row">
            <button
              class="btn btn-secondary"
              type="button"
              :disabled="isCancelling"
              @click="cancelDialogOpen = true"
            >
              {{ isCancelling ? 'Membatalkan...' : 'Batalkan Booking' }}
            </button>
          </div>
        </section>

        <section v-if="booking.payment" class="surface-card info-card">
          <h2 class="card-heading">Ringkasan Pembayaran Simulasi</h2>
          <dl class="kv-grid">
            <div><dt class="muted-text">Total</dt><dd><PriceText :amount="booking.payment.total_amount" /></dd></div>
            <div><dt class="muted-text">Minimal DP</dt><dd><PriceText :amount="booking.payment.deposit_amount" /></dd></div>
            <div><dt class="muted-text">Jumlah Tercatat</dt><dd><PriceText :amount="booking.payment.amount_paid" /></dd></div>
            <div><dt class="muted-text">Status</dt><dd><StatusBadge type="payment" :status="booking.payment.status" /></dd></div>
          </dl>
          <p class="muted-text sim-note">
            Pembayaran dicatat manual oleh pengelola venue tanpa payment gateway. Tidak ada refund otomatis pada v1.
          </p>
        </section>
      </div>

      <ConfirmDialog
        :open="cancelDialogOpen"
        title="Batalkan Pengajuan Booking?"
        message="Pelanggan hanya dapat membatalkan booking berstatus Menunggu Konfirmasi."
        confirm-label="Ya, Batalkan"
        :destructive="true"
        :show-note-field="true"
        note-label="Alasan pembatalan (opsional)"
        @cancel="cancelDialogOpen = false"
        @confirm="confirmCancel"
      />
    </template>
  </div>
</template>

<style scoped>
.page-stack {
  display: grid;
  gap: var(--space-5);
}

.breadcrumb a {
  font-size: 0.9rem;
  font-weight: 500;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.detail-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-4);
}

.code-label {
  font-size: 0.8125rem;
}

.page-title {
  font-size: clamp(1.6rem, 3.2vw, 2.2rem);
}

.badge-group {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.info-banner {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-info);
  background-color: var(--color-info-bg);
  color: var(--color-info);
  font-size: 0.875rem;
}

.detail-grid {
  display: grid;
  gap: var(--space-5);
  align-items: start;
}

.info-card {
  display: grid;
  gap: var(--space-4);
}

.card-heading {
  font-size: 1.1rem;
}

.kv-grid {
  display: grid;
  gap: var(--space-3);
  margin: 0;
}

.kv-grid dt {
  font-size: 0.78rem;
}

.kv-grid dd {
  margin: 0;
  font-weight: 600;
}

.action-row {
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-concrete);
}

.sim-note {
  font-size: 0.8125rem;
}

@media (min-width: 768px) {
  .kv-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 1280px) {
  .detail-grid {
    grid-template-columns: 1.2fr 0.8fr;
  }
}
</style>
