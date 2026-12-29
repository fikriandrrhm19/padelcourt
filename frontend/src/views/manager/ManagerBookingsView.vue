<script setup>
import { computed, ref } from 'vue'
import BookingTable from '../../components/manager/BookingTable.vue'
import PaymentPanel from '../../components/manager/PaymentPanel.vue'
import StatusBadge from '../../components/common/StatusBadge.vue'
import DemoNoticeBanner from '../../components/common/DemoNoticeBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import ConfirmDialog from '../../components/common/ConfirmDialog.vue'
import { derivePaymentStatus } from '../../utils/bookingRules'
import { DEMO_SAMPLE_BOOKINGS } from '../../data/demoFixtures'

const rows = ref(DEMO_SAMPLE_BOOKINGS.map((b) => ({ ...b, payment: { ...b.payment } })))
const statusFilter = ref('')
const searchQuery = ref('')
const selectedId = ref(rows.value[0]?.id ?? null)
const notice = ref('')
const dialogState = ref({ open: false, targetStatus: null, title: '', message: '', destructive: false, showNote: false })

const filteredRows = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return rows.value.filter((item) => {
    const matchStatus = !statusFilter.value || item.status === statusFilter.value
    const matchQuery =
      !q ||
      item.booking_code.toLowerCase().includes(q) ||
      item.customer_name.toLowerCase().includes(q) ||
      item.court_name.toLowerCase().includes(q)
    return matchStatus && matchQuery
  })
})

const selectedBooking = computed(() => rows.value.find((item) => item.id === selectedId.value) || null)

function openAction(targetStatus, title, message, destructive = false, showNote = false) {
  dialogState.value = { open: true, targetStatus, title, message, destructive, showNote }
}

function confirmAction(note) {
  if (!selectedBooking.value || !dialogState.value.targetStatus) return
  selectedBooking.value.status = dialogState.value.targetStatus
  if (note) selectedBooking.value.cancellation_note = note
  notice.value = `Pratinjau lokal: status ${selectedBooking.value.booking_code} diperbarui (belum tersimpan ke PostgreSQL).`
  dialogState.value.open = false
}

function handleSavePayment({ amount_paid, payment_note }) {
  if (!selectedBooking.value?.payment) return
  const p = selectedBooking.value.payment
  p.amount_paid = amount_paid
  p.payment_note = payment_note
  p.status = derivePaymentStatus(amount_paid, p.deposit_amount, p.total_amount)
  notice.value = `Pratinjau lokal: pembayaran kumulatif ${selectedBooking.value.booking_code} diperbarui (simulasi UI).`
}
</script>

<template>
  <div class="manager-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Antrian Booking</h1>
      <p class="muted-text">
        Pengelola dapat menyetujui, menolak, membatalkan (<em>Menunggu/Dikonfirmasi</em>), dan menandai selesai setelah jam berakhir. Booking <em>Selesai</em> tidak dapat dibatalkan.
      </p>
    </header>

    <DemoNoticeBanner />

    <div class="surface-card filters">
      <div class="field">
        <label for="mgr-search">Cari Kode / Pelanggan / Lapangan</label>
        <input id="mgr-search" v-model="searchQuery" type="search" placeholder="PDL-DEMO..." />
      </div>
      <div class="field">
        <label for="mgr-status">Status Booking</label>
        <select id="mgr-status" v-model="statusFilter">
          <option value="">Semua Status</option>
          <option value="pending">Menunggu Konfirmasi</option>
          <option value="confirmed">Dikonfirmasi</option>
          <option value="completed">Selesai</option>
          <option value="rejected">Ditolak</option>
          <option value="cancelled">Dibatalkan</option>
        </select>
      </div>
    </div>

    <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

    <EmptyState
      v-if="filteredRows.length === 0"
      title="Tidak ada booking yang cocok"
      description="Ubah filter pencarian untuk melihat data contoh lainnya."
    />

    <BookingTable
      v-else
      :bookings="filteredRows"
      :selected-id="selectedId"
      @select="(booking) => (selectedId = booking.id)"
    />

    <section v-if="selectedBooking" class="surface-card detail-panel" aria-label="Panel kelola booking terpilih">
      <header class="panel-head">
        <div>
          <h2 class="panel-heading">{{ selectedBooking.booking_code }}</h2>
          <p class="muted-text sub">{{ selectedBooking.customer_name }} &middot; {{ selectedBooking.court_name }}</p>
        </div>
        <StatusBadge type="booking" :status="selectedBooking.status" />
      </header>

      <div class="action-buttons">
        <button
          v-if="selectedBooking.status === 'pending'"
          class="btn btn-primary"
          type="button"
          @click="openAction('confirmed', 'Setujui Booking?', 'Status booking akan berubah menjadi Dikonfirmasi.')"
        >
          Setujui
        </button>
        <button
          v-if="selectedBooking.status === 'pending'"
          class="btn btn-secondary"
          type="button"
          @click="openAction('rejected', 'Tolak Booking?', 'Slot waktu akan kembali tersedia.', true, true)"
        >
          Tolak
        </button>
        <button
          v-if="['pending', 'confirmed'].includes(selectedBooking.status)"
          class="btn btn-secondary"
          type="button"
          @click="openAction('cancelled', 'Batalkan Booking?', 'Tidak ada refund otomatis pada v1.', true, true)"
        >
          Batalkan
        </button>
        <button
          v-if="selectedBooking.status === 'confirmed'"
          class="btn btn-secondary"
          type="button"
          @click="openAction('completed', 'Tandai Selesai?', 'Pada backend, aksi ini hanya diizinkan setelah waktu akhir booking lewat.')"
        >
          Tandai Selesai
        </button>
      </div>

      <PaymentPanel
        v-if="selectedBooking.payment"
        :payment="selectedBooking.payment"
        :disabled="['rejected', 'cancelled'].includes(selectedBooking.status)"
        @save="handleSavePayment"
      />
    </section>

    <ConfirmDialog
      :open="dialogState.open"
      :title="dialogState.title"
      :message="dialogState.message"
      :destructive="dialogState.destructive"
      :show-note-field="dialogState.showNote"
      @cancel="dialogState.open = false"
      @confirm="confirmAction"
    />
  </div>
</template>

<style scoped>
.manager-stack { display: grid; gap: var(--space-5); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.6rem, 3vw, 2.2rem); }
.filters { display: grid; gap: var(--space-4); }
.info-banner {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-info);
  background-color: var(--color-info-bg);
  color: var(--color-info);
  font-size: 0.875rem;
}
.detail-panel { display: grid; gap: var(--space-4); }
.panel-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: var(--space-3); }
.panel-heading { font-size: 1.15rem; }
.sub { font-size: 0.875rem; }
.action-buttons { display: flex; flex-wrap: wrap; gap: var(--space-3); }
@media (min-width: 768px) {
  .filters { grid-template-columns: 2fr 1fr; }
}
</style>
