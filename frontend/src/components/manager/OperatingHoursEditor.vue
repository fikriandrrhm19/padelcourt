<script setup>
import { ref, watch } from 'vue'
import { isWholeHourString, parseHour } from '../../utils/bookingRules'

const props = defineProps({
  schedule: {
    type: Array,
    required: true,
  },
})

const emit = defineEmits(['save'])

const draftRows = ref([])
const errorMessage = ref('')

const HOUR_OPTIONS = Array.from({ length: 24 }, (_, hour) => `${String(hour).padStart(2, '0')}:00`)

watch(
  () => props.schedule,
  (rows) => {
    draftRows.value = rows.map((row) => ({ ...row }))
    errorMessage.value = ''
  },
  { immediate: true },
)

function handleToggleClosed(row) {
  if (row.is_closed) {
    row.open_time = null
    row.close_time = null
  } else {
    row.open_time = '07:00'
    row.close_time = '22:00'
  }
}

function handleSubmit() {
  errorMessage.value = ''
  for (const row of draftRows.value) {
    if (row.is_closed) continue
    if (!isWholeHourString(row.open_time) || !isWholeHourString(row.close_time)) {
      errorMessage.value = `Jam operasional ${row.day_name} harus berada pada batas jam penuh (HH:00).`
      return
    }
    const openHour = parseHour(row.open_time)
    const closeHour = parseHour(row.close_time)
    if (openHour >= closeHour || closeHour > 23) {
      errorMessage.value = `Pada hari ${row.day_name}, jam buka harus lebih awal dari jam tutup (maks. 23:00 WIB).`
      return
    }
  }
  emit(
    'save',
    draftRows.value.map((row) => ({ ...row })),
  )
}
</script>

<template>
  <form class="hours-form" @submit.prevent="handleSubmit">
    <p class="muted-text form-note">
      Jam operasional memakai batas jam penuh (WIB) dan tidak melewati tengah malam (maksimum 23:00 WIB).
    </p>

    <div class="rows-list">
      <div v-for="row in draftRows" :key="row.day_of_week" class="day-row">
        <span class="day-name">{{ row.day_name }}</span>

        <label class="closed-toggle">
          <input v-model="row.is_closed" type="checkbox" @change="handleToggleClosed(row)" />
          Tutup
        </label>

        <div class="time-pair">
          <label class="sr-only" :for="`open-${row.day_of_week}`">Jam buka {{ row.day_name }}</label>
          <select :id="`open-${row.day_of_week}`" v-model="row.open_time" :disabled="row.is_closed">
            <option v-for="opt in HOUR_OPTIONS.slice(0, 23)" :key="opt" :value="opt">{{ opt }}</option>
          </select>

          <span class="muted-text">s/d</span>

          <label class="sr-only" :for="`close-${row.day_of_week}`">Jam tutup {{ row.day_name }}</label>
          <select :id="`close-${row.day_of_week}`" v-model="row.close_time" :disabled="row.is_closed">
            <option v-for="opt in HOUR_OPTIONS.slice(1)" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>
      </div>
    </div>

    <p v-if="errorMessage" class="field-error" role="alert">{{ errorMessage }}</p>

    <div>
      <button class="btn btn-primary" type="submit">Simpan Pratinjau Jadwal</button>
    </div>
  </form>
</template>

<style scoped>
.hours-form {
  display: grid;
  gap: var(--space-4);
}

.form-note {
  font-size: 0.8125rem;
}

.rows-list {
  display: grid;
  gap: var(--space-3);
}

.day-row {
  display: grid;
  gap: var(--space-2) var(--space-4);
  align-items: center;
  padding: var(--space-3);
  border-radius: var(--radius-input);
  background-color: var(--color-surface-muted);
  border: 1px solid var(--color-concrete);
}

.day-name {
  font-weight: 600;
}

.closed-toggle {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  font-size: 0.875rem;
  cursor: pointer;
}

.time-pair {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.time-pair select {
  padding: 0.45rem 0.65rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
  background-color: var(--color-white);
}

.time-pair select:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.field-error {
  color: var(--color-error);
  font-size: 0.875rem;
  font-weight: 500;
}

@media (min-width: 768px) {
  .day-row {
    grid-template-columns: 120px 100px 1fr;
  }
}
</style>
