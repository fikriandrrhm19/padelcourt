<script setup>
defineProps({
  slots: {
    type: Array,
    default: () => [],
  },
  selectedIndices: {
    type: Array,
    default: () => [],
  },
  isClosed: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['select-slot'])

const REASON_LABELS = {
  booked: 'Sudah Dipesan',
  past: 'Sudah Lewat',
  exceeds_closing: 'Melewati Tutup',
}

function getSlotStatusLabel(slot, isSelected) {
  if (isSelected) return 'Dipilih'
  if (slot.available) return 'Tersedia'
  return REASON_LABELS[slot.reason] || 'Tidak Tersedia'
}
</script>

<template>
  <section class="surface-card slot-picker" aria-labelledby="slot-picker-title">
    <header class="slot-header">
      <div>
        <h2 id="slot-picker-title" class="slot-title">Pilih Slot Waktu (WIB)</h2>
        <p class="muted-text slot-hint">
          Pilih 1–4 jam penuh yang berurutan. Slot yang tidak tersedia tidak dapat dipilih.
        </p>
      </div>
      <div class="slot-legend" aria-label="Keterangan status slot">
        <span class="legend-item"><span class="swatch swatch-open" aria-hidden="true"></span> Tersedia</span>
        <span class="legend-item"><span class="swatch swatch-selected" aria-hidden="true"></span> Dipilih</span>
        <span class="legend-item"><span class="swatch swatch-closed" aria-hidden="true"></span> Tidak Tersedia</span>
      </div>
    </header>

    <p v-if="isClosed" class="closed-notice">
      Lapangan tutup pada hari yang dipilih. Silakan pilih tanggal lain.
    </p>

    <div v-else-if="slots.length === 0" class="closed-notice">
      Tidak ada slot jam operasional untuk tanggal ini.
    </div>

    <div v-else class="slot-grid" role="group" aria-label="Daftar slot per jam">
      <button
        v-for="(slot, index) in slots"
        :key="slot.start_at"
        type="button"
        class="slot-btn"
        :class="{
          'is-selected': selectedIndices.includes(index),
          'is-unavailable': !slot.available,
        }"
        :disabled="!slot.available"
        :aria-pressed="selectedIndices.includes(index)"
        @click="emit('select-slot', index)"
      >
        <span class="slot-time">{{ slot.local_start }}–{{ slot.local_end }}</span>
        <span class="slot-state">{{ getSlotStatusLabel(slot, selectedIndices.includes(index)) }}</span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.slot-picker {
  display: grid;
  gap: var(--space-5);
}

.slot-header {
  display: grid;
  gap: var(--space-3);
}

.slot-title {
  font-size: 1.125rem;
}

.slot-hint {
  margin-top: var(--space-1);
  font-size: 0.875rem;
}

.slot-legend {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-4);
  font-size: 0.8125rem;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
}

.swatch {
  width: 0.9rem;
  height: 0.9rem;
  border-radius: 4px;
  border: 1px solid var(--color-border);
}

.swatch-open {
  background-color: var(--color-white);
}

.swatch-selected {
  background-color: var(--color-accent);
  border-color: var(--color-ink);
}

.swatch-closed {
  background-color: var(--color-surface-muted);
  border-style: dashed;
}

.closed-notice {
  padding: var(--space-4);
  border-radius: var(--radius-input);
  background-color: var(--color-surface-muted);
  border: 1px dashed var(--color-border);
  font-size: 0.9375rem;
}

.slot-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-3);
}

.slot-btn {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: var(--space-3);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-border);
  background-color: var(--color-white);
  color: var(--color-ink);
  cursor: pointer;
  text-align: left;
  transition: border-color 120ms ease, background-color 120ms ease;
}

.slot-btn:hover:not(:disabled) {
  border-color: var(--color-ink);
}

.slot-btn.is-selected {
  background-color: var(--color-accent);
  border-color: var(--color-ink);
  color: var(--color-ink);
}

.slot-btn.is-unavailable {
  background-color: var(--color-surface-muted);
  border-style: dashed;
  color: var(--color-text-secondary);
  cursor: not-allowed;
}

.slot-time {
  font-size: 0.9375rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.slot-state {
  font-size: 0.75rem;
}

@media (min-width: 768px) {
  .slot-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (min-width: 1280px) {
  .slot-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}
</style>
