<script setup>
import OccupancyChart from '../../components/manager/OccupancyChart.vue'

const kpiCards = [
  { id: 'pending', label: 'Menunggu Konfirmasi' },
  { id: 'confirmed', label: 'Dikonfirmasi' },
  { id: 'completed', label: 'Selesai' },
  { id: 'occupancy', label: 'Okupansi Lapangan Aktif' },
]
</script>

<template>
  <div class="dashboard-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Ringkasan Pengelola</h1>
      <p class="muted-text">
        Angka ringkasan dan grafik okupansi sengaja dikosongkan sampai endpoint dashboard PostgreSQL terhubung (Phase 5–6).
      </p>
    </header>

    <section class="kpi-grid" aria-label="Ringkasan metrik">
      <article v-for="card in kpiCards" :key="card.id" class="surface-card kpi-card">
        <p class="kpi-label muted-text">{{ card.label }}</p>
        <p class="kpi-value">—</p>
      </article>
    </section>

    <OccupancyChart
      :items="[]"
      title="Okupansi Lapangan Aktif"
      range-label="Menunggu integrasi API"
    />
  </div>
</template>

<style scoped>
.dashboard-stack { display: grid; gap: var(--space-6); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.6rem, 3vw, 2.2rem); }
.kpi-grid { display: grid; gap: var(--space-4); }
.kpi-card { display: flex; flex-direction: column; gap: var(--space-2); }
.kpi-label { font-size: 0.875rem; }
.kpi-value { font-size: 1.75rem; font-weight: 700; font-variant-numeric: tabular-nums; }
@media (min-width: 768px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (min-width: 1280px) {
  .kpi-grid { grid-template-columns: repeat(4, 1fr); }
}
</style>
