<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import StatusBadge from '../../components/common/StatusBadge.vue'
import PriceText from '../../components/common/PriceText.vue'
import DemoNoticeBanner from '../../components/common/DemoNoticeBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import ConfirmDialog from '../../components/common/ConfirmDialog.vue'
import { formatWibDate, formatWibTimeRange } from '../../utils/format'
import { DEMO_SAMPLE_BOOKINGS } from '../../data/demoFixtures'

const route = useRoute()

const sourceBooking = computed(() =>
  DEMO_SAMPLE_BOOKINGS.find((item) => item.id === Number(route.params.bookingId)) || null,
)
const localStatus = ref(null)
const localNote = ref(null)
const cancelDialogOpen = ref(false)
const notice = ref('')

const currentStatus = computed(() => localStatus.value || sourceBooking.value?.status || 'pending')

function confirmCancel(note) {
  localStatus.value = 'cancelled'
  localNote.value = note
  cancelDialogOpen.value = false
  notice.value = 'Pratinjau lokal: status diubah sementara menjadi Dibatalkan (tidak tersimpan ke database).'
}
</script>

<template>
  <div class="container page-stack">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <RouterLink to="/bookings">&larr; Kembali ke Booking Saya</RouterLink>
    </nav>

    <DemoNoticeBanner />

    <EmptyState
      v-if="!sourceBooking"
      title="Booking tidak ditemukan"
      description="Data contoh booking dengan ID tersebut tidak tersedia."
    >
      <template #action>
        <RouterLink class="btn btn-primary" to="/bookings">Kembali ke Daftar Booking</RouterLink>
      </template>
    </EmptyState>

    <template v-else>
      <header class="detail-header">
        <div>
          <p class="muted-text code-label">Kode Booking</p>
          <h1 class="display-heading page-title">{{ sourceBooking.booking_code }}</h1>
        </div>
        <div class="badge-group">
          <StatusBadge type="booking" :status="currentStatus" />
          <StatusBadge v-if="sourceBooking.payment" type="payment" :status="sourceBooking.payment.status" />
        </div>
      </header>

      <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

      <div class="detail-grid">
        <section class="surface-card info-card">
          <h2 class="card-heading">Detail Jadwal &amp; Snapshot Harga</h2>
          <dl class="kv-grid">
            <div><dt class="muted-text">Venue</dt><dd>{{ sourceBooking.venue_name }}</dd></div>
            <div><dt class="muted-text">Lapangan</dt><dd>{{ sourceBooking.court_name }}</dd></div>
            <div><dt class="muted-text">Tanggal</dt><dd>{{ formatWibDate(sourceBooking.start_at) }}</dd></div>
            <div><dt class="muted-text">Waktu</dt><dd>{{ formatWibTimeRange(sourceBooking.start_at, sourceBooking.end_at) }} ({{ sourceBooking.duration_hours }} jam)</dd></div>
            <div><dt class="muted-text">Tarif / Jam</dt><dd><PriceText :amount="sourceBooking.hourly_rate_snapshot" /></dd></div>
            <div><dt class="muted-text">Total Tagihan</dt><dd><PriceText :amount="sourceBooking.total_price" /></dd></div>
            <div v-if="localNote || sourceBooking.cancellation_note">
              <dt class="muted-text">Catatan Pembatalan</dt>
              <dd>{{ localNote || sourceBooking.cancellation_note }}</dd>
            </div>
          </dl>

          <div v-if="currentStatus === 'pending'" class="action-row">
            <button class="btn btn-secondary" type="button" @click="cancelDialogOpen = true">
              Batalkan Booking
            </button>
          </div>
        </section>

        <section v-if="sourceBooking.payment" class="surface-card info-card">
          <h2 class="card-heading">Ringkasan Pembayaran Simulasi</h2>
          <dl class="kv-grid">
            <div><dt class="muted-text">Total</dt><dd><PriceText :amount="sourceBooking.payment.total_amount" /></dd></div>
            <div><dt class="muted-text">Minimal DP (30%)</dt><dd><PriceText :amount="sourceBooking.payment.deposit_amount" /></dd></div>
            <div><dt class="muted-text">Jumlah Tercatat</dt><dd><PriceText :amount="sourceBooking.payment.amount_paid" /></dd></div>
            <div><dt class="muted-text">Status</dt><dd><StatusBadge type="payment" :status="sourceBooking.payment.status" /></dd></div>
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
