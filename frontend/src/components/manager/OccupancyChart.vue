<script setup>
import { computeOccupancyPct } from '../../utils/bookingRules'

defineProps({
  items: {
    type: Array,
    default: () => [],
  },
  title: {
    type: String,
    default: 'Okupansi Lapangan Aktif',
  },
  rangeLabel: {
    type: String,
    default: '',
  },
})

function getPercentage(item) {
  if (item.occupancy_pct !== undefined) return item.occupancy_pct
  return computeOccupancyPct(item.booked_hours, item.available_hours)
}

function getBarWidth(item) {
  const pct = getPercentage(item)
  if (pct === null || Number.isNaN(Number(pct))) return '0%'
  return `${Math.min(100, Math.max(0, Number(pct)))}%`
}
</script>

<template>
  <section class="surface-card occupancy-card" aria-labelledby="occupancy-chart-title">
    <header class="chart-header">
      <div>
        <h2 id="occupancy-chart-title" class="chart-title">{{ title }}</h2>
        <p class="muted-text chart-caption">
          Rumus: (jam booking <strong>Dikonfirmasi + Selesai</strong>) / jam operasional
          lapangan aktif &times; 100. Booking <em>Menunggu Konfirmasi</em> dikecualikan.
        </p>
      </div>
      <span v-if="rangeLabel" class="range-chip">{{ rangeLabel }}</span>
    </header>

    <p v-if="items.length === 0" class="muted-text empty-msg">
      Belum ada data okupansi untuk rentang tanggal yang dipilih.
    </p>

    <ul v-else class="bar-list">
      <li v-for="item in items" :key="item.label" class="bar-row">
        <div class="bar-meta">
          <span class="bar-label">{{ item.label }}</span>
          <span class="bar-stats muted-text">
            {{ item.booked_hours }} / {{ item.available_hours }} jam
            <strong>
              ({{ getPercentage(item) === null ? '-' : `${getPercentage(item)}%` }})
            </strong>
          </span>
        </div>
        <div
          class="bar-track"
          role="progressbar"
          :aria-valuenow="getPercentage(item) ?? 0"
          aria-valuemin="0"
          aria-valuemax="100"
          :aria-label="`${item.label}: ${getPercentage(item) === null ? 'tidak ada jam operasional' : `${getPercentage(item)}%`}`"
        >
          <div class="bar-fill" :style="{ width: getBarWidth(item) }"></div>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.occupancy-card {
  display: grid;
  gap: var(--space-5);
}

.chart-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-3);
}

.chart-title {
  font-size: 1.125rem;
}

.chart-caption {
  margin-top: var(--space-1);
  font-size: 0.8125rem;
  max-width: 64ch;
}

.range-chip {
  padding: 0.2rem 0.65rem;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-border);
  font-size: 0.75rem;
  font-weight: 600;
}

.empty-msg {
  padding: var(--space-4);
  border-radius: var(--radius-input);
  background-color: var(--color-surface-muted);
  border: 1px dashed var(--color-border);
  font-size: 0.9rem;
}

.bar-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: var(--space-4);
}

.bar-row {
  display: grid;
  gap: var(--space-2);
}

.bar-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
  font-size: 0.875rem;
}

.bar-label {
  font-weight: 600;
}

.bar-stats {
  font-variant-numeric: tabular-nums;
  font-size: 0.8125rem;
}

.bar-track {
  width: 100%;
  height: 14px;
  border-radius: var(--radius-pill);
  background-color: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background-color: var(--color-accent);
  border-right: 1px solid var(--color-ink);
  transition: width 180ms ease;
}
</style>
