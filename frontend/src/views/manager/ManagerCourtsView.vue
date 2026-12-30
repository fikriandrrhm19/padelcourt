<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import PricingForm from '../../components/manager/PricingForm.vue'
import OperatingHoursEditor from '../../components/manager/OperatingHoursEditor.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import ConfirmDialog from '../../components/common/ConfirmDialog.vue'
import {
  createManagerCourt,
  deleteManagerCourt,
  getCourtOperatingHours,
  getCourtPricing,
  listManagerVenueCourts,
  listManagerVenues,
  replaceCourtOperatingHours,
  replaceCourtPricing,
  updateManagerCourt,
} from '../../services/managerService'

const venues = ref([])
const selectedVenueId = ref(null)
const courts = ref([])
const selectedCourtId = ref(null)
const activeTab = ref('pricing')
const pricing = ref({ weekday: 0, weekend: 0 })
const operatingHours = ref([])
const newCourtName = ref('')
const isLoading = ref(true)
const isMutating = ref(false)
const errorMessage = ref('')
const notice = ref('')
const toggleDialogOpen = ref(false)
const deleteDialogOpen = ref(false)

const selectedCourt = computed(
  () => courts.value.find((court) => court.id === selectedCourtId.value) || null,
)

async function loadCourtConfig(courtId) {
  if (!courtId) return
  try {
    const [priceRes, hoursRes] = await Promise.all([
      getCourtPricing(courtId),
      getCourtOperatingHours(courtId),
    ])
    const priceItems = Array.isArray(priceRes) ? priceRes : []
    pricing.value = {
      weekday: Number(priceItems.find((p) => p.day_type === 'weekday')?.hourly_rate || 0),
      weekend: Number(priceItems.find((p) => p.day_type === 'weekend')?.hourly_rate || 0),
    }
    operatingHours.value = Array.isArray(hoursRes) ? hoursRes : []
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat konfigurasi lapangan.'
  }
}

async function loadCourts(venueId) {
  if (!venueId) {
    courts.value = []
    selectedCourtId.value = null
    return
  }
  try {
    const res = await listManagerVenueCourts(venueId)
    courts.value = Array.isArray(res) ? res : []
    selectedCourtId.value = courts.value[0]?.id ?? null
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar lapangan.'
  }
}

async function init() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const res = await listManagerVenues()
    venues.value = Array.isArray(res) ? res : []
    selectedVenueId.value = venues.value[0]?.id ?? null
    await loadCourts(selectedVenueId.value)
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar venue pengelola.'
  } finally {
    isLoading.value = false
  }
}

async function handleCreateCourt() {
  const name = newCourtName.value.trim()
  if (!name || !selectedVenueId.value) return
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const created = await createManagerCourt(selectedVenueId.value, { name })
    courts.value.push(created)
    selectedCourtId.value = created.id
    newCourtName.value = ''
    notice.value = `Lapangan "${created.name}" dibuat dalam status Nonaktif. Lengkapi harga & jadwal sebelum mengaktifkan.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal menambahkan lapangan.'
  } finally {
    isMutating.value = false
  }
}

async function handleSavePricing(nextPricing) {
  if (!selectedCourt.value) return
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    await replaceCourtPricing(selectedCourt.value.id, [
      { day_type: 'weekday', hourly_rate: Number(nextPricing.weekday) },
      { day_type: 'weekend', hourly_rate: Number(nextPricing.weekend) },
    ])
    pricing.value = { ...nextPricing }
    notice.value = `Tarif ${selectedCourt.value.name} berhasil disimpan.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal menyimpan tarif lapangan.'
  } finally {
    isMutating.value = false
  }
}

async function handleSaveHours(nextSchedule) {
  if (!selectedCourt.value) return
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const updated = await replaceCourtOperatingHours(selectedCourt.value.id, nextSchedule)
    operatingHours.value = Array.isArray(updated) ? updated : nextSchedule
    notice.value = `Jam operasional ${selectedCourt.value.name} berhasil disimpan.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal menyimpan jam operasional.'
  } finally {
    isMutating.value = false
  }
}

async function confirmToggleActive() {
  if (!selectedCourt.value) return
  toggleDialogOpen.value = false
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const updated = await updateManagerCourt(selectedCourt.value.id, {
      is_active: !selectedCourt.value.is_active,
    })
    const idx = courts.value.findIndex((c) => c.id === updated.id)
    if (idx >= 0) courts.value[idx] = updated
    notice.value = `Status ${updated.name} diubah menjadi ${updated.is_active ? 'Aktif' : 'Nonaktif'}.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal mengubah status lapangan.'
  } finally {
    isMutating.value = false
  }
}

async function confirmDeleteCourt() {
  if (!selectedCourt.value) return
  deleteDialogOpen.value = false
  isMutating.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const targetId = selectedCourt.value.id
    await deleteManagerCourt(targetId)
    courts.value = courts.value.filter((c) => c.id !== targetId)
    selectedCourtId.value = courts.value[0]?.id ?? null
    notice.value = 'Lapangan berhasil dihapus.'
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal menghapus lapangan.'
  } finally {
    isMutating.value = false
  }
}

watch(selectedVenueId, (nextId) => {
  if (!isLoading.value) loadCourts(nextId)
})
watch(selectedCourtId, loadCourtConfig)
onMounted(init)
</script>

<template>
  <div class="manager-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Lapangan, Harga &amp; Jam Operasional</h1>
      <p class="muted-text">
        Nonaktifkan lapangan alih-alih menghapus bila memiliki riwayat booking.
      </p>
    </header>

    <ErrorBanner v-if="errorMessage" :message="errorMessage" />
    <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

    <LoadingState v-if="isLoading" label="Memuat data lapangan..." />
    <EmptyState
      v-else-if="venues.length === 0"
      title="Belum ada venue ditugaskan"
      description="Hubungi administrator untuk menugaskan venue ke akun pengelola ini."
    />

    <template v-else>
      <div class="surface-card venue-bar">
        <div class="field">
          <label for="court-venue-select">Venue</label>
          <select id="court-venue-select" v-model="selectedVenueId">
            <option v-for="venue in venues" :key="venue.id" :value="venue.id">
              {{ venue.name }}
            </option>
          </select>
        </div>

        <form class="add-court-form" @submit.prevent="handleCreateCourt">
          <div class="field">
            <label for="new-court-name">Tambah Lapangan Baru</label>
            <input
              id="new-court-name"
              v-model="newCourtName"
              type="text"
              placeholder="Contoh: Court 3 Panoramic"
              required
            />
          </div>
          <button class="btn btn-primary" type="submit" :disabled="isMutating">Tambah</button>
        </form>
      </div>

      <div class="courts-layout">
        <section class="surface-card list-card" aria-label="Daftar lapangan">
          <h2 class="section-label">Daftar Lapangan ({{ courts.length }})</h2>
          <p v-if="courts.length === 0" class="muted-text item-price">Belum ada lapangan.</p>
          <div v-else class="court-list">
            <button
              v-for="court in courts"
              :key="court.id"
              type="button"
              class="court-item"
              :class="{ selected: court.id === selectedCourtId }"
              @click="selectedCourtId = court.id"
            >
              <div class="item-top">
                <strong>{{ court.name }}</strong>
                <span class="state-chip" :class="court.is_active ? 'on' : 'off'">
                  {{ court.is_active ? 'Aktif' : 'Nonaktif' }}
                </span>
              </div>
              <span class="muted-text item-price">{{ court.description || 'Lapangan padel' }}</span>
            </button>
          </div>
        </section>

        <section v-if="selectedCourt" class="surface-card editor-card">
          <header class="editor-head">
            <div>
              <h2 class="editor-title">{{ selectedCourt.name }}</h2>
              <p class="muted-text item-price">{{ selectedCourt.description || '-' }}</p>
            </div>
            <div style="display: flex; gap: var(--space-2);">
              <button
                class="btn btn-secondary"
                type="button"
                :disabled="isMutating"
                @click="toggleDialogOpen = true"
              >
                {{ selectedCourt.is_active ? 'Nonaktifkan' : 'Aktifkan' }}
              </button>
              <button
                class="btn btn-secondary"
                type="button"
                :disabled="isMutating"
                @click="deleteDialogOpen = true"
              >
                Hapus
              </button>
            </div>
          </header>

          <div class="tabs" role="tablist" aria-label="Pengaturan lapangan">
            <button
              type="button"
              role="tab"
              class="tab-btn"
              :aria-selected="activeTab === 'pricing'"
              :class="{ active: activeTab === 'pricing' }"
              @click="activeTab = 'pricing'"
            >
              Harga
            </button>
            <button
              type="button"
              role="tab"
              class="tab-btn"
              :aria-selected="activeTab === 'hours'"
              :class="{ active: activeTab === 'hours' }"
              @click="activeTab = 'hours'"
            >
              Jam Operasional
            </button>
          </div>

          <PricingForm
            v-if="activeTab === 'pricing'"
            :pricing="pricing"
            @save="handleSavePricing"
          />

          <OperatingHoursEditor
            v-else
            :schedule="operatingHours"
            @save="handleSaveHours"
          />
        </section>
      </div>
    </template>

    <ConfirmDialog
      :open="toggleDialogOpen"
      :title="selectedCourt?.is_active ? 'Nonaktifkan Lapangan?' : 'Aktifkan Lapangan?'"
      message="Lapangan nonaktif disembunyikan dari pencarian publik. Aktivasi memerlukan tarif & jadwal 7 hari lengkap."
      :destructive="Boolean(selectedCourt?.is_active)"
      @cancel="toggleDialogOpen = false"
      @confirm="confirmToggleActive"
    />

    <ConfirmDialog
      :open="deleteDialogOpen"
      title="Hapus Lapangan?"
      message="Hanya lapangan tanpa riwayat booking yang dapat dihapus."
      confirm-label="Ya, Hapus"
      :destructive="true"
      @cancel="deleteDialogOpen = false"
      @confirm="confirmDeleteCourt"
    />
  </div>
</template>

<style scoped>
.manager-stack { display: grid; gap: var(--space-5); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.6rem, 3vw, 2.2rem); }
.info-banner {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-info);
  background-color: var(--color-info-bg);
  color: var(--color-info);
  font-size: 0.875rem;
}
.venue-bar { display: grid; gap: var(--space-4); align-items: end; }
.add-court-form { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: end; }
.courts-layout { display: grid; gap: var(--space-5); align-items: start; }
.list-card, .editor-card { display: grid; gap: var(--space-4); }
.section-label { font-size: 1rem; }
.court-list { display: grid; gap: var(--space-2); }
.court-item {
  display: grid;
  gap: var(--space-1);
  padding: var(--space-3);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-border);
  background-color: var(--color-white);
  text-align: left;
  cursor: pointer;
}
.court-item.selected { background-color: var(--color-surface-muted); border-color: var(--color-ink); }
.item-top { display: flex; flex-wrap: wrap; justify-content: space-between; gap: var(--space-2); font-size: 0.9rem; }
.item-price { font-size: 0.8125rem; }
.state-chip { padding: 0.1rem 0.55rem; border-radius: var(--radius-pill); border: 1px solid currentColor; font-size: 0.72rem; font-weight: 600; }
.state-chip.on { color: var(--color-success); background-color: var(--color-success-bg); }
.state-chip.off { color: var(--color-text-secondary); background-color: var(--color-surface-muted); }
.editor-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3); }
.editor-title { font-size: 1.15rem; }
.tabs { display: flex; gap: var(--space-2); border-bottom: 1px solid var(--color-border); padding-bottom: var(--space-2); }
.tab-btn {
  padding: 0.45rem 1rem;
  border-radius: var(--radius-pill);
  border: 1px solid transparent;
  background: transparent;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}
.tab-btn.active { background-color: var(--color-accent); color: var(--color-ink); border-color: var(--color-ink); }
@media (min-width: 768px) {
  .venue-bar { grid-template-columns: 1fr 1.5fr; }
}
@media (min-width: 1280px) {
  .courts-layout { grid-template-columns: 320px 1fr; }
}
</style>
