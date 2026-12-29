<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SlotPicker from '../../components/venue/SlotPicker.vue'
import BookingSummary from '../../components/venue/BookingSummary.vue'
import DemoNoticeBanner from '../../components/common/DemoNoticeBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { useAuthStore } from '../../stores/auth'
import { nextContiguousSlotSelection } from '../../utils/bookingRules'
import { buildDemoSlots, getDemoCourtById, getDemoVenueById } from '../../data/demoFixtures'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const court = computed(() => getDemoCourtById(route.params.courtId))
const venue = computed(() => (court.value ? getDemoVenueById(court.value.venue_id) : null))

const selectedDate = ref('2027-01-15')
const selectedIndices = ref([])
const feedbackNotice = ref('')

const availability = computed(() => {
  if (!court.value || !court.value.is_active) {
    return { isClosed: true, dayType: 'weekday', hourlyRate: 0, slots: [] }
  }
  return buildDemoSlots(court.value, selectedDate.value)
})

watch(selectedDate, () => {
  selectedIndices.value = []
  feedbackNotice.value = ''
})

const startLabel = computed(() => {
  if (selectedIndices.value.length === 0) return ''
  return availability.value.slots[selectedIndices.value[0]]?.local_start || ''
})

const endLabel = computed(() => {
  if (selectedIndices.value.length === 0) return ''
  const lastIndex = selectedIndices.value[selectedIndices.value.length - 1]
  return availability.value.slots[lastIndex]?.local_end || ''
})

function handleSelectSlot(index) {
  feedbackNotice.value = ''
  selectedIndices.value = nextContiguousSlotSelection(
    availability.value.slots,
    selectedIndices.value,
    index,
    4,
  )
}

function handleSubmitBooking() {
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
    feedbackNotice.value =
      'Pratinjau: pilihan jadwal disimpan di memori sementara. Pada Phase 6, pengguna akan diarahkan ke halaman Masuk lalu kembali ke ringkasan ini.'
    return
  }

  feedbackNotice.value =
    'Pratinjau UI saja — pengiriman booking nyata dan proteksi anti-clash PostgreSQL diaktifkan pada Phase 5–6.'
}

function goToLogin() {
  router.push('/login')
}
</script>

<template>
  <div class="container page-stack">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <RouterLink :to="venue ? `/venues/${venue.id}` : '/venues'">
        &larr; Kembali ke {{ venue ? venue.name : 'Daftar Venue' }}
      </RouterLink>
    </nav>

    <DemoNoticeBanner />

    <EmptyState
      v-if="!court || !court.is_active || !venue"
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
        <p class="muted-text">{{ venue.name }} &middot; {{ venue.area }}</p>
      </header>

      <div class="surface-card date-bar">
        <div class="field date-field">
          <label for="booking-date">Pilih Tanggal Main (Asia/Jakarta — WIB)</label>
          <input id="booking-date" v-model="selectedDate" type="date" />
        </div>
        <p class="muted-text date-note">
          Slot contoh pada jam 10:00 dan 19:00 ditandai <em>Sudah Dipesan</em> untuk menguji interaksi pemilihan slot.
        </p>
      </div>

      <p v-if="feedbackNotice" class="info-banner" role="status">
        <span>{{ feedbackNotice }}</span>
        <button v-if="!authStore.isAuthenticated" class="btn btn-secondary inline-btn" type="button" @click="goToLogin">
          Buka Halaman Masuk
        </button>
      </p>

      <div class="booking-layout">
        <SlotPicker
          :slots="availability.slots"
          :selected-indices="selectedIndices"
          :is-closed="availability.isClosed"
          @select-slot="handleSelectSlot"
        />

        <BookingSummary
          :venue-name="venue.name"
          :court-name="court.name"
          :local-date="selectedDate"
          :day-type="availability.dayType"
          :hourly-rate="availability.hourlyRate"
          :start-label="startLabel"
          :end-label="endLabel"
          :duration-hours="selectedIndices.length"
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
