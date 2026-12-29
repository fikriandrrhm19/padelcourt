<script setup>
import { computed, ref } from 'vue'
import DemoNoticeBanner from '../../components/common/DemoNoticeBanner.vue'
import { DEMO_VENUES } from '../../data/demoFixtures'

const selectedVenueId = ref(DEMO_VENUES[0]?.id ?? null)
const selectedVenue = computed(() =>
  DEMO_VENUES.find((venue) => venue.id === selectedVenueId.value) || null,
)
</script>

<template>
  <div class="manager-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Detail Venue Ditugaskan</h1>
      <p class="muted-text">
        Pengelola hanya dapat mengakses venue yang terhubung dengan akunnya (diverifikasi backend).
      </p>
    </header>

    <DemoNoticeBanner />

    <div class="surface-card selector-box">
      <div class="field">
        <label for="assigned-venue-select">Pilih Venue (Data Contoh)</label>
        <select id="assigned-venue-select" v-model="selectedVenueId">
          <option v-for="venue in DEMO_VENUES" :key="venue.id" :value="venue.id">
            {{ venue.name }}
          </option>
        </select>
      </div>
    </div>

    <section v-if="selectedVenue" class="surface-card detail-card" aria-label="Informasi venue">
      <dl class="kv-grid">
        <div>
          <dt class="muted-text">Nama Venue</dt>
          <dd>{{ selectedVenue.name }}</dd>
        </div>
        <div>
          <dt class="muted-text">Area</dt>
          <dd>{{ selectedVenue.area }}</dd>
        </div>
        <div>
          <dt class="muted-text">Alamat</dt>
          <dd>{{ selectedVenue.address }}</dd>
        </div>
        <div>
          <dt class="muted-text">Lapangan Aktif</dt>
          <dd>{{ selectedVenue.active_court_count }}</dd>
        </div>
        <div>
          <dt class="muted-text">Deskripsi</dt>
          <dd>{{ selectedVenue.description }}</dd>
        </div>
      </dl>
      <p class="muted-text note">
        Catatan: fitur ubah metadata venue serta field <em>facilities</em>/<em>rules</em> menunggu konfirmasi keputusan <code>D-023</code>.
      </p>
    </section>
  </div>
</template>

<style scoped>
.manager-stack { display: grid; gap: var(--space-5); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.6rem, 3vw, 2.2rem); }
.selector-box { max-width: 420px; }
.detail-card { display: grid; gap: var(--space-4); }
.kv-grid { display: grid; gap: var(--space-4); margin: 0; }
.kv-grid dt { font-size: 0.78rem; margin-bottom: 2px; }
.kv-grid dd { margin: 0; font-weight: 600; }
.note { font-size: 0.8125rem; }
@media (min-width: 768px) {
  .kv-grid { grid-template-columns: repeat(2, 1fr); }
}
</style>
