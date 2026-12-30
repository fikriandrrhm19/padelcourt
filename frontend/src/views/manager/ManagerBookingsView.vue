<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import BookingTable from '../../components/manager/BookingTable.vue'
import PaymentPanel from '../../components/manager/PaymentPanel.vue'
import StatusBadge from '../../components/common/StatusBadge.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import ConfirmDialog from '../../components/common/ConfirmDialog.vue'
import {
  listManagerBookings,
  updateManagerBookingPayment,
  updateManagerBookingStatus,
} from '../../services/managerService'

const rows = ref([])
const total = ref(0)
const statusFilter = ref('')
const searchQuery = ref('')
const selectedId = ref(null)
const isLoading = ref(true)
const isMutating = ref(false)
const errorMessage = ref('')
const notice = ref('')
const dialogState = ref({
  open: false,
  targetStatus: null,
  title: '',
  message: '',
  destructive: false,
  showNote: false,
})

let searchTimer = null

const selectedBooking = computed(
  () => rows.value.find((item) => item.id === selectedId.value) || null,
)

async function loadBookings() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const res = await listManagerBookings({
      status: statusFilter.value || undefined,
      q: searchQuery.value.trim() || undefined,
      page: 1,
      page_size: 25,
    })
    const items = Array.isArray(res?.items) ? res.items : []
    rows.value = items
    total.value = typeof res?.total === 'number' ? res.total : items.length
    if (!items.some((b) => b.id === selectedId.value)) {
      selectedId.value = items[0]?.id ?? null
    }
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar booking pengelola.'
  } finally {
    isLoading.value = false
  }
}

function replaceRow(updated) {
  const idx = rows.value.findIndex((b) => b.id === updated.id)
  if (idx >= 0) rows.value[idx] = updated
}

function openAction(targetStatus, title, message, destructive = false, showNote = false) {
  dialogState.value = { open: true, targetStatus, title, message, destructive, showNote }
}

async function confirmAction(note) {
  if (!selectedBooking.value || !dialogState.value.targetStatus) return
  const target = dialogState.value.targetStatus
  dialogState.value.open = false
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const updated = await updateManagerBookingStatus(selectedBooking.value.id, {
      status: target,
      cancellation_note: note || null,
    })
    replaceRow(updated)
    notice.value = `Status booking ${updated.booking_code} berhasil diperbarui.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memperbarui status booking.'
  } finally {
    isMutating.value = false
  }
}

async function handleSavePayment({ amount_paid, payment_note }) {
  if (!selectedBooking.value) return
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const updated = await updateManagerBookingPayment(selectedBooking.value.id, {
      amount_paid,
      payment_note: payment_note || null,
    })
    replaceRow(updated)
    notice.value = `Pembayaran kumulatif ${updated.booking_code} berhasil disimpan.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memperbarui pembayaran booking.'
  } finally {
    isMutating.value = false
  }
}

watch(statusFilter, loadBookings)
watch(searchQuery, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadBookings, 250)
})

onMounted(loadBookings)
</script>

<template>
  <div class="manager-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Antrian Booking</h1>
      <p class="muted-text">
        Setujui, tolak, batalkan (<em>Menunggu/Dikonfirmasi</em>), tandai selesai setelah waktu bermain berakhir,
        dan catat pembayaran kumulatif simulasi.
      </p>
    </header>

    <div class="surface-card filters">
      <div class="field">
        <label for="mgr-search">Cari Kode Booking</label>
        <input id="mgr-search" v-model="searchQuery" type="search" placeholder="PDL-..." />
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

    <ErrorBanner v-if="errorMessage" :message="errorMessage" />
    <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

    <LoadingState v-if="isLoading" label="Memuat antrian booking..." />
    <EmptyState
      v-else-if="rows.length === 0"
      title="Tidak ada booking yang cocok"
      description="Ubah filter pencarian untuk melihat booking lainnya."
    />

    <BookingTable
      v-else
      :bookings="rows"
      :selected-id="selectedId"
      @select="(booking) => (selectedId = booking.id)"
    />

    <section
      v-if="selectedBooking"
      class="surface-card detail-panel"
      aria-label="Panel kelola booking terpilih"
    >
      <header class="panel-head">
        <div>
          <h2 class="panel-heading">{{ selectedBooking.booking_code }}</h2>
          <p class="muted-text sub">
            Lapangan #{{ selectedBooking.court_id }} &middot; {{ selectedBooking.duration_hours }} jam
          </p>
        </div>
        <StatusBadge type="booking" :status="selectedBooking.status" />
      </header>

      <div class="action-buttons">
        <button
          v-if="selectedBooking.status === 'pending'"
          class="btn btn-primary"
          type="button"
          :disabled="isMutating"
          @click="openAction('confirmed', 'Setujui Booking?', 'Status booking akan berubah menjadi Dikonfirmasi.')"
        >
          Setujui
        </button>
        <button
          v-if="selectedBooking.status === 'pending'"
          class="btn btn-secondary"
          type="button"
          :disabled="isMutating"
          @click="openAction('rejected', 'Tolak Booking?', 'Slot waktu akan kembali tersedia.', true, true)"
        >
          Tolak
        </button>
        <button
          v-if="['pending', 'confirmed'].includes(selectedBooking.status)"
          class="btn btn-secondary"
          type="button"
          :disabled="isMutating"
          @click="openAction('cancelled', 'Batalkan Booking?', 'Tidak ada refund otomatis pada v1.', true, true)"
        >
          Batalkan
        </button>
        <button
          v-if="selectedBooking.status === 'confirmed'"
          class="btn btn-secondary"
          type="button"
          :disabled="isMutating"
          @click="openAction('completed', 'Tandai Selesai?', 'Aksi ini hanya diizinkan setelah waktu akhir booking lewat.')"
        >
          Tandai Selesai
        </button>
      </div>

      <PaymentPanel
        v-if="selectedBooking.payment"
        :payment="selectedBooking.payment"
        :disabled="isMutating || ['rejected', 'cancelled'].includes(selectedBooking.status)"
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
