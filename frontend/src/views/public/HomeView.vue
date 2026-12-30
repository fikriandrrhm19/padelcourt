<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import VenueCard from '../../components/venue/VenueCard.vue'
import LoadingState from '../../components/common/LoadingState.vue'
import ErrorBanner from '../../components/common/ErrorBanner.vue'
import EmptyState from '../../components/common/EmptyState.vue'
import { listVenues } from '../../services/venueService'

const router = useRouter()
const venues = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const searchArea = ref('')
const searchDate = ref('')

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

function handleQuickSearch() {
  const query = {}
  if (searchArea.value.trim()) query.area = searchArea.value.trim()
  if (searchDate.value) query.date = searchDate.value
  router.push({ path: '/venues', query })
}

onMounted(loadFeaturedVenues)
</script>

<template>
  <div class="home-page">
    <section class="hero-section" aria-labelledby="hero-heading">
      <div class="hero-court-pattern" aria-hidden="true"></div>
      <div class="hero-shade" aria-hidden="true"></div>

      <div class="container hero-content">
        <div class="eyebrow eyebrow-light">
          <span class="eyebrow-line"></span>
          <span>THE COURT IS YOURS</span>
        </div>
        <h1 id="hero-heading" class="display-heading hero-title">
          FIND YOUR<br />
          <span>COURT.</span><br />
          OWN THE GAME.
        </h1>
        <div class="hero-bottom">
          <p class="hero-lead">
            Temukan venue padel berdinding kaca, cek ketersediaan slot per jam dalam zona waktu
            WIB, dan amankan jadwal main tanpa bentrok.
          </p>
          <RouterLink class="round-link" to="/venues" aria-label="Jelajahi lapangan padel">
            &#8600;
          </RouterLink>
        </div>
      </div>

      <div class="hero-side-label" aria-hidden="true">PLAY DIFFERENT. PLAY PADEL.</div>
    </section>

    <section class="container quick-search" aria-label="Pencarian cepat venue">
      <div class="search-intro">
        <span class="eyebrow">MAKE IT A MATCH</span>
        <h2 class="display-heading search-heading">Where are we<br /><em>playing?</em></h2>
      </div>
      <form class="search-panel" @submit.prevent="handleQuickSearch">
        <label class="search-field">
          <small>LOKASI / AREA</small>
          <input
            v-model="searchArea"
            type="text"
            placeholder="Contoh: South Jakarta"
          />
        </label>
        <label class="search-field">
          <small>TANGGAL MAIN</small>
          <input v-model="searchDate" type="date" />
        </label>
        <button class="btn btn-primary search-submit" type="submit">
          Find a court &#8599;
        </button>
      </form>
    </section>

    <section class="container featured-section" aria-labelledby="featured-heading">
      <header class="section-head">
        <div>
          <span class="eyebrow">COURTS WORTH PLAYING</span>
          <h2 id="featured-heading" class="display-heading section-title">
            Venue Padel <em>Aktif.</em>
          </h2>
        </div>
        <RouterLink class="text-link" to="/venues">Lihat Semua &#8599;</RouterLink>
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

    <section class="manifesto-section" aria-label="PadelCourt manifesto">
      <div class="container manifesto-inner">
        <span class="eyebrow eyebrow-light">
          <span class="eyebrow-line"></span>
          <span>MORE THAN A GAME</span>
        </span>
        <h2 class="display-heading manifesto-title">
          GOOD PEOPLE.<br />
          <span>GREAT RALLIES.</span><br />
          BETTER DAYS.
        </h2>
        <p class="manifesto-copy">
          Dari servis pertama sampai poin terakhir, temukan lapangan padel terbaik untuk bermain,
          terhubung, dan kembali lagi setiap minggu.
        </p>
        <RouterLink class="btn btn-primary" to="/venues">
          Find your next court &#8599;
        </RouterLink>
      </div>
    </section>

    <section class="container steps-section" aria-labelledby="steps-heading">
      <div class="steps-head">
        <span class="eyebrow">NO BACK-AND-FORTH. JUST PLAY.</span>
        <h2 id="steps-heading" class="display-heading section-title">
          Tiga langkah.<br /><em>Game on.</em>
        </h2>
      </div>
      <div class="steps-grid">
        <article class="step-item">
          <span class="step-number">01</span>
          <h3 class="display-heading">Pilih Venue &amp; Lapangan</h3>
          <p class="muted-text">
            Lihat daftar venue padel aktif beserta tarif sewa hari kerja dan akhir pekan dalam Rupiah.
          </p>
        </article>
        <article class="step-item">
          <span class="step-number">02</span>
          <h3 class="display-heading">Tentukan Jam Main</h3>
          <p class="muted-text">
            Cek ketersediaan slot secara real-time dan pilih 1-4 jam berturut-turut (WIB).
          </p>
        </article>
        <article class="step-item">
          <span class="step-number">03</span>
          <h3 class="display-heading">Tunggu Konfirmasi</h3>
          <p class="muted-text">
            Pengajuan berstatus Menunggu Konfirmasi hingga disetujui oleh pengelola venue.
          </p>
        </article>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home-page {
  display: grid;
  gap: var(--space-16);
}

/* Full-bleed dark editorial hero with subtle padel-court glass/mesh grid */
.hero-section {
  position: relative;
  overflow: hidden;
  background-color: var(--color-ink);
  color: var(--color-white);
  padding-block: 4.5rem 4rem;
  margin-top: calc(var(--space-6) * -1);
}

.hero-court-pattern {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(to right, rgba(212, 248, 61, 0.08) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(212, 248, 61, 0.08) 1px, transparent 1px),
    radial-gradient(circle at 78% 35%, rgba(212, 248, 61, 0.16), transparent 46%);
  background-size: 64px 64px, 64px 64px, 100% 100%;
  pointer-events: none;
}

.hero-shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(120deg, rgba(16, 17, 13, 0.94) 35%, rgba(16, 17, 13, 0.6) 100%);
  pointer-events: none;
}

.hero-content {
  position: relative;
  z-index: 2;
  display: grid;
  gap: var(--space-6);
}

.hero-title {
  font-size: clamp(2.8rem, 8.5vw, 6.2rem);
  font-weight: 700;
  line-height: 0.95;
  letter-spacing: -0.01em;
}

.hero-title span {
  color: var(--color-accent);
}

.hero-bottom {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-6);
  max-width: 720px;
}

.hero-lead {
  max-width: 48ch;
  color: rgba(255, 255, 255, 0.78);
  font-size: 1.02rem;
}

.round-link {
  display: grid;
  place-items: center;
  width: 58px;
  height: 58px;
  border-radius: 50%;
  background-color: var(--color-accent);
  color: var(--color-ink);
  font-size: 1.5rem;
  font-weight: 700;
  transition: transform 150ms ease, background-color 150ms ease;
}

.round-link:hover {
  transform: translate(2px, 2px);
  background-color: var(--color-accent-hover);
}

.hero-side-label {
  display: none;
}

/* Quick search band */
.quick-search {
  display: grid;
  gap: var(--space-6);
  align-items: end;
}

.search-heading {
  margin-top: var(--space-2);
  font-size: clamp(1.9rem, 4vw, 2.75rem);
  line-height: 1.02;
}

.search-heading em,
.section-title em {
  font-style: italic;
  font-weight: 400;
}

.search-panel {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4);
  background-color: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}

.search-field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding: 0.6rem 0.8rem;
  background-color: var(--color-white);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
}

.search-field small {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: var(--color-text-secondary);
}

.search-field input {
  border: 0;
  outline: none;
  padding: 0;
  background: transparent;
  font-size: 0.95rem;
}

.search-submit {
  width: 100%;
  min-height: 52px;
}

/* Featured section */
.featured-section,
.steps-section {
  display: grid;
  gap: var(--space-6);
}

.section-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-3);
}

.section-title {
  margin-top: var(--space-2);
  font-size: clamp(1.85rem, 3.6vw, 2.65rem);
  line-height: 1.02;
}

.text-link {
  font-size: 0.9rem;
  font-weight: 700;
  border-bottom: 2px solid var(--color-ink);
  padding-bottom: 0.15rem;
}

.venue-grid,
.steps-grid {
  display: grid;
  gap: var(--space-5);
}

/* Manifesto dark band */
.manifesto-section {
  position: relative;
  overflow: hidden;
  background-color: var(--color-ink);
  color: var(--color-white);
  padding-block: 4.5rem;
}

.manifesto-inner {
  position: relative;
  z-index: 2;
  display: grid;
  justify-items: start;
  gap: var(--space-5);
}

.manifesto-title {
  font-size: clamp(2.4rem, 6.5vw, 4.75rem);
  line-height: 0.96;
}

.manifesto-title span {
  color: var(--color-accent);
}

.manifesto-copy {
  max-width: 48ch;
  color: rgba(255, 255, 255, 0.78);
}

.manifesto-number {
  position: absolute;
  right: var(--space-6);
  bottom: var(--space-5);
  font-family: var(--font-display);
  font-size: clamp(1.8rem, 4vw, 3rem);
  letter-spacing: 0.08em;
  color: rgba(255, 255, 255, 0.16);
}

.manifesto-number span {
  color: var(--color-accent);
}

/* Steps grid */
.step-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-6);
  border-top: 2px solid var(--color-ink);
  background-color: var(--color-surface-muted);
}

.step-number {
  font-family: var(--font-display);
  font-size: 2rem;
  font-weight: 700;
  color: var(--color-ink);
}

@media (min-width: 768px) {
  .search-panel {
    grid-template-columns: 1fr 1fr auto;
    align-items: stretch;
  }

  .search-submit {
    width: auto;
    padding-inline: 1.75rem;
  }

  .venue-grid,
  .steps-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 1280px) {
  .hero-section {
    margin-top: calc(var(--space-10) * -1);
    padding-block: 6.5rem 5.5rem;
  }

  .hero-side-label {
    display: block;
    position: absolute;
    right: -4.2rem;
    top: 50%;
    transform: translateY(-50%) rotate(90deg);
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.22em;
    color: rgba(255, 255, 255, 0.55);
  }

  .quick-search {
    grid-template-columns: 0.9fr 1.6fr;
  }

  .venue-grid,
  .steps-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}
</style>
