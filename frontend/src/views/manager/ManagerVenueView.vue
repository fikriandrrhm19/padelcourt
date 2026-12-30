<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { listManagerVenues, updateManagerVenue } from '../../services/managerService'

const venues = ref([])
const selectedVenueId = ref(null)
const form = ref({ name: '', area: '', address: '', description: '', rules: '' })
const isLoading = ref(true)
const isSaving = ref(false)
const errorMessage = ref('')
const notice = ref('')

const selectedVenue = computed(
  () => venues.value.find((venue) => venue.id === selectedVenueId.value) || null,
)

function syncForm(venue) {
  if (!venue) return
  form.value = {
    name: venue.name || '',
    area: venue.area || '',
    address: venue.address || '',
    description: venue.description || '',
    rules: venue.rules || '',
  }
}

async function loadVenues() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const res = await listManagerVenues()
    venues.value = Array.isArray(res) ? res : []
    selectedVenueId.value = venues.value[0]?.id ?? null
    syncForm(venues.value[0] || null)
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar venue pengelola.'
  } finally {
    isLoading.value = false
  }
}

async function handleSave() {
  if (!selectedVenue.value) return
  isSaving.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const updated = await updateManagerVenue(selectedVenue.value.id, {
      name: form.value.name.trim(),
      area: form.value.area.trim(),
      address: form.value.address.trim(),
      description: form.value.description.trim() || null,
      rules: form.value.rules.trim() || null,
    })
    const idx = venues.value.findIndex((v) => v.id === updated.id)
    if (idx >= 0) venues.value[idx] = updated
    syncForm(updated)
    notice.value = `Data venue "${updated.name}" berhasil disimpan.`
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memperbarui detail venue.'
  } finally {
    isSaving.value = false
  }
}

watch(selectedVenue, syncForm)
onMounted(loadVenues)
</script>

<template>
  <div class="manager-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Detail Venue Ditugaskan</h1>
      <p class="muted-text">
        Pengelola hanya dapat mengakses dan memperbarui venue yang terhubung dengan akunnya.
      </p>
    </header>

    <ErrorBanner v-if="errorMessage" :message="errorMessage" />
    <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

    <LoadingState v-if="isLoading" label="Memuat venue ditugaskan..." />
    <EmptyState
      v-else-if="venues.length === 0"
      title="Belum ada venue ditugaskan"
      description="Hubungi administrator untuk menugaskan venue ke akun pengelola ini."
    />

    <template v-else>
      <div class="surface-card selector-box">
        <div class="field">
          <label for="assigned-venue-select">Pilih Venue</label>
          <select id="assigned-venue-select" v-model="selectedVenueId">
            <option v-for="venue in venues" :key="venue.id" :value="venue.id">
              {{ venue.name }}
            </option>
          </select>
        </div>
      </div>

      <form v-if="selectedVenue" class="surface-card detail-card" @submit.prevent="handleSave">
        <div class="kv-grid">
          <div class="field">
            <label for="venue-name">Nama Venue</label>
            <input id="venue-name" v-model="form.name" type="text" required />
          </div>
          <div class="field">
            <label for="venue-area">Area</label>
            <input id="venue-area" v-model="form.area" type="text" required />
          </div>
          <div class="field">
            <label for="venue-address">Alamat</label>
            <input id="venue-address" v-model="form.address" type="text" required />
          </div>
          <div class="field">
            <label for="venue-desc">Deskripsi</label>
            <textarea id="venue-desc" v-model="form.description" rows="3" />
          </div>
          <div class="field">
            <label for="venue-rules">Peraturan Venue</label>
            <textarea id="venue-rules" v-model="form.rules" rows="3" />
          </div>
        </div>

        <div>
          <button class="btn btn-primary" type="submit" :disabled="isSaving">
            {{ isSaving ? 'Menyimpan...' : 'Simpan Perubahan' }}
          </button>
        </div>
      </form>
    </template>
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
.selector-box { max-width: 420px; }
.detail-card { display: grid; gap: var(--space-4); }
.kv-grid { display: grid; gap: var(--space-4); }
@media (min-width: 768px) {
  .kv-grid { grid-template-columns: repeat(2, 1fr); }
}
</style>
