<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SlotPicker from '../../components/venue/SlotPicker.vue'
import BookingSummary from '../../components/venue/BookingSummary.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { useAuthStore } from '../../stores/auth'
import { nextContiguousSlotSelection } from '../../utils/bookingRules'
import { getCourtAvailability, getCourtDetail } from '../../services/venueService'
import { createBooking } from '../../services/bookingService'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

function todayWibIso() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(new Date())
}

const court = ref(null)
const selectedDate = ref(todayWibIso())
const selectedIndices = ref([])
const availability = ref({ isClosed: false, dayType: 'weekday', hourlyRate: 0, slots: [] })
const isLoadingCourt = ref(true)
const isLoadingSlots = ref(false)
const isSubmitting = ref(false)
const notFound = ref(false)
const errorMessage = ref('')
const feedbackNotice = ref('')

const startLabel = computed(() => {
  if (selectedIndices.value.length === 0) return ''
  return availability.value.slots[selectedIndices.value[0]]?.local_start || ''
})

const endLabel = computed(() => {
  if (selectedIndices.value.length === 0) return ''
  const lastIndex = selectedIndices.value[selectedIndices.value.length - 1]
  return availability.value.slots[lastIndex]?.local_end || ''
})

async function loadAvailability() {
  if (!court.value) return
  isLoadingSlots.value = true
  errorMessage.value = ''
  try {
    const res = await getCourtAvailability(court.value.id, {
      date: selectedDate.value,
      duration_hours: 1,
    })
    availability.value = {
      isClosed: Boolean(res.is_closed),
      dayType: res.day_type || 'weekday',
      hourlyRate: Number(res.hourly_rate || 0),
      slots: Array.isArray(res.slots) ? res.slots : [],
    }
  } catch (err) {
    availability.value = { isClosed: false, dayType: 'weekday', hourlyRate: 0, slots: [] }
    errorMessage.value = err?.message || 'Gagal memuat ketersediaan lapangan.'
  } finally {
    isLoadingSlots.value = false
  }
}

async function restorePendingSelectionIfMatches() {
  const pending = authStore.consumePendingBookingSelection()
  if (!pending || !court.value || pending.court_id !== court.value.id) return
  if (pending.date && pending.date !== selectedDate.value) {
    selectedDate.value = pending.date
    await loadAvailability()
  }
  const startIdx = availability.value.slots.findIndex((s) => s.start_at === pending.start_at)
  if (startIdx >= 0) {
    const restored = []
    for (let i = 0; i < (pending.duration_hours || 1); i += 1) {
      const slot = availability.value.slots[startIdx + i]
      if (slot && slot.available) restored.push(startIdx + i)
      else break
    }
    selectedIndices.value = restored
  }
}

async function loadCourt() {
  isLoadingCourt.value = true
  errorMessage.value = ''
  notFound.value = false
  try {
    const courtId = Number(route.params.courtId)
    court.value = await getCourtDetail(courtId)
    await loadAvailability()
    await restorePendingSelectionIfMatches()
  } catch (err) {
    if (err?.status === 404) {
      notFound.value = true
      court.value = null
    } else {
      errorMessage.value = err?.message || 'Gagal memuat detail lapangan.'
    }
  } finally {
    isLoadingCourt.value = false
  }
}

watch(selectedDate, () => {
  selectedIndices.value = []
  feedbackNotice.value = ''
  loadAvailability()
})

function handleSelectSlot(index) {
  feedbackNotice.value = ''
  errorMessage.value = ''
  selectedIndices.value = nextContiguousSlotSelection(
    availability.value.slots,
    selectedIndices.value,
    index,
    4,
  )
}

async function handleSubmitBooking() {
  if (selectedIndices.value.length === 0 || !court.value) return
  const firstSlot = availability.value.slots[selectedIndices.value[0]]
  const selection = {
    court_id: court.value.id,
    date: selectedDate.value,
    start_at: firstSlot.start_at,
    duration_hours: selectedIndices.value.length,
  }

  if (!authStore.isAuthenticated) {
    authStore.setPendingBookingSelection(selection)
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }

  if (!authStore.isCustomer) {
    errorMessage.value = 'Hanya akun pelanggan yang dapat membuat pengajuan booking.'
    return
  }

  isSubmitting.value = true
  errorMessage.value = ''
  feedbackNotice.value = ''
  try {
    const created = await createBooking({
      court_id: selection.court_id,
      start_at: selection.start_at,
      duration_hours: selection.duration_hours,
    })
    await router.push({ name: 'booking-detail', params: { bookingId: created.id } })
  } catch (err) {
    if (err?.status === 409 && err?.code === 'BOOKING_SLOT_UNAVAILABLE') {
      errorMessage.value =
        'Slot yang dipilih baru saja dipesan oleh pengguna lain. Ketersediaan telah diperbarui.'
      selectedIndices.value = []
      await loadAvailability()
    } else {
      errorMessage.value = err?.message || 'Gagal membuat booking. Silakan coba lagi.'
    }
  } finally {
    isSubmitting.value = false
  }
}

watch(() => route.params.courtId, loadCourt)
onMounted(loadCourt)
</script>

<template>
  <div class="container page-stack">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <RouterLink :to="court ? `/venues/${court.venue_id}` : '/venues'">
        &larr; Kembali ke {{ court ? 'Detail Venue' : 'Daftar Venue' }}
      </RouterLink>
    </nav>

    <LoadingState v-if="isLoadingCourt" label="Memuat detail lapangan..." />
    <EmptyState
      v-else-if="notFound || !court"
      title="Lapangan tidak tersedia"
      description="Lapangan tidak ditemukan atau sedang nonaktif sehingga tidak dapat dipesan."
    >
      <template #action>
        <RouterLink class="btn btn-primary" to="/venues">Jelajahi Venue</RouterLink>
      </template>
    </EmptyState>

    <template v-else>
      <header class="page-heading">
        <h1 class="display-heading page-title">{{ court.name }}</h1>
        <p class="muted-text">{{ court.description || 'Lapangan padel aktif siap dipesan.' }}</p>
      </header>

      <div class="surface-card date-bar">
        <div class="field date-field">
          <label for="booking-date">Pilih Tanggal Main (Asia/Jakarta - WIB)</label>
          <input id="booking-date" v-model="selectedDate" type="date" :min="todayWibIso()" />
        </div>
        <p class="muted-text date-note">
          Pilih 1-4 slot jam penuh berturut-turut. Harga akhir dihitung oleh server.
        </p>
      </div>

      <ErrorBanner v-if="errorMessage" :message="errorMessage" />
      <p v-if="feedbackNotice" class="info-banner" role="status">{{ feedbackNotice }}</p>

      <div class="booking-layout">
        <LoadingState v-if="isLoadingSlots" label="Memuat slot tersedia..." />
        <SlotPicker
          v-else
          :slots="availability.slots"
          :selected-indices="selectedIndices"
          :is-closed="availability.isClosed"
          @select-slot="handleSelectSlot"
        />

        <BookingSummary
          :venue-name="court.venue_name || `Venue #${court.venue_id}`"
          :court-name="court.name"
          :local-date="selectedDate"
          :day-type="availability.dayType"
          :hourly-rate="availability.hourlyRate"
          :start-label="startLabel"
          :end-label="endLabel"
          :duration-hours="selectedIndices.length"
          :submitting="isSubmitting"
          @submit="handleSubmitBooking"
        />
      </div>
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

.page-heading {
  display: grid;
  gap: var(--space-1);
}

.page-title {
  font-size: clamp(1.7rem, 3.5vw, 2.4rem);
}

.date-bar {
  display: grid;
  gap: var(--space-3);
  align-items: end;
}

.date-field {
  max-width: 280px;
}

.date-note {
  font-size: 0.8125rem;
}

.info-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-info);
  background-color: var(--color-info-bg);
  color: var(--color-info);
  font-size: 0.875rem;
}

.inline-btn {
  padding: 0.35rem 0.85rem;
  font-size: 0.8125rem;
}

.booking-layout {
  display: grid;
  gap: var(--space-5);
  align-items: start;
}

@media (min-width: 768px) {
  .date-bar {
    grid-template-columns: auto 1fr;
    gap: var(--space-5);
  }
}

@media (min-width: 1280px) {
  .booking-layout {
    grid-template-columns: 1.4fr 0.6fr;
  }
}
</style>
