<script setup>
import { onMounted, ref } from 'vue'
import VenueCard from '../../components/venue/VenueCard.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { listVenues } from '../../services/venueService'

const venues = ref([])
const isLoading = ref(true)
const errorMessage = ref('')

async function loadFeaturedVenues() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const res = await listVenues({ limit: 6, offset: 0 })
    venues.value = Array.isArray(res) ? res : []
  } catch (err) {
    errorMessage.value = err?.message || 'Gagal memuat daftar venue padel.'
  } finally {
    isLoading.value = false
  }
}

onMounted(loadFeaturedVenues)
</script>

<template>
  <div class="container home-page">
    <section class="hero" aria-labelledby="hero-heading">
      <div class="hero-copy">
        <p class="eyebrow">Pemesanan Lapangan Padel</p>
        <h1 id="hero-heading" class="display-heading hero-title">
          Pesan Lapangan Padel Tanpa Bentrok Jadwal
        </h1>
        <p class="hero-lead muted-text">
          Temukan venue padel berdinding kaca, cek ketersediaan slot per jam dalam zona waktu WIB,
          dan pantau konfirmasi pengelola dalam satu platform.
        </p>
        <div class="hero-actions">
          <RouterLink class="btn btn-primary" to="/venues">Jelajahi Lapangan</RouterLink>
          <RouterLink class="btn btn-secondary" to="/register">Buat Akun Pelanggan</RouterLink>
        </div>
      </div>

      <figure class="hero-media" aria-label="Placeholder foto lapangan padel">
        <div class="padel-placeholder">
          <span class="placeholder-label">Placeholder Lapangan Padel</span>
          <span class="placeholder-note">
            Foto padel terverifikasi (dinding kaca, pagar mesh, raket padel solid)
            akan ditambahkan setelah aset berlisensi tersedia.
          </span>
        </div>
      </figure>
    </section>

    <section class="featured-section" aria-labelledby="featured-heading">
      <header class="section-head">
        <h2 id="featured-heading" class="display-heading section-title">Venue Padel Aktif</h2>
        <RouterLink class="text-link" to="/venues">Lihat Semua &rarr;</RouterLink>
      </header>

      <LoadingState v-if="isLoading" label="Memuat venue padel..." />
      <ErrorBanner v-else-if="errorMessage" :message="errorMessage" />
      <EmptyState
        v-else-if="venues.length === 0"
        title="Belum ada venue aktif"
        description="Saat ini belum ada venue padel aktif yang tersedia untuk dipesan."
      />
      <div v-else class="venue-grid">
        <VenueCard v-for="venue in venues" :key="venue.id" :venue="venue" />
      </div>
    </section>

    <section class="steps-section" aria-labelledby="steps-heading">
      <h2 id="steps-heading" class="display-heading section-title">Cara Kerja Booking</h2>
      <div class="steps-grid">
        <article class="surface-card step-card">
          <span class="step-index">01</span>
          <h3>Pilih Venue &amp; Lapangan</h3>
          <p class="muted-text">
            Lihat daftar venue padel aktif beserta tarif sewa hari kerja dan akhir pekan dalam Rupiah.
          </p>
        </article>

        <article class="surface-card step-card">
          <span class="step-index">02</span>
          <h3>Tentukan Jam Main</h3>
          <p class="muted-text">
            Pilih tanggal dan 1–4 jam berturut-turut pada jam operasional penuh (WIB).
          </p>
        </article>

        <article class="surface-card step-card">
          <span class="step-index">03</span>
          <h3>Tunggu Konfirmasi</h3>
          <p class="muted-text">
            Pengajuan berstatus Menunggu Konfirmasi hingga disetujui oleh pengelola venue.
          </p>
        </article>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home-page { display: grid; gap: var(--space-12); }
.hero { display: grid; gap: var(--space-6); align-items: center; }
.hero-copy { display: flex; flex-direction: column; gap: var(--space-4); }
.eyebrow {
  width: fit-content;
  padding: 0.2rem 0.65rem;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-ink);
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.hero-title { font-size: clamp(2.1rem, 5vw, 3.6rem); }
.hero-lead { max-width: 56ch; font-size: 1.05rem; }
.hero-actions { display: flex; flex-wrap: wrap; gap: var(--space-3); margin-top: var(--space-2); }
.hero-media { margin: 0; }
.padel-placeholder {
  aspect-ratio: 4 / 3;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding: var(--space-6);
  text-align: center;
  border-radius: var(--radius-card);
  border: 1px dashed var(--color-ink);
  background-color: var(--color-surface-muted);
}
.placeholder-label { font-family: var(--font-display); font-size: 1.25rem; text-transform: uppercase; }
.placeholder-note { max-width: 36ch; font-size: 0.875rem; color: var(--color-text-secondary); }
.featured-section, .steps-section { display: grid; gap: var(--space-5); }
.section-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: var(--space-3); }
.section-title { font-size: clamp(1.5rem, 3vw, 2.2rem); }
.text-link { font-size: 0.9rem; font-weight: 600; text-decoration: underline; text-underline-offset: 4px; }
.venue-grid, .steps-grid { display: grid; gap: var(--space-4); }
.step-card { display: flex; flex-direction: column; gap: var(--space-3); }
.step-index {
  width: fit-content;
  padding: 0.15rem 0.55rem;
  border-radius: var(--radius-pill);
  background-color: var(--color-accent);
  color: var(--color-ink);
  font-size: 0.75rem;
  font-weight: 700;
}
@media (min-width: 768px) {
  .hero { grid-template-columns: 1.15fr 0.85fr; gap: var(--space-8); }
  .venue-grid, .steps-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (min-width: 1280px) {
  .venue-grid, .steps-grid { grid-template-columns: repeat(3, 1fr); }
}
</style>
