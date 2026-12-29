<script setup>
import { ref, watch } from 'vue'
import { DAY_TYPE_LABELS } from '../../utils/labels'

const props = defineProps({
  pricing: {
    type: Object,
    required: true,
  },
})

const emit = defineEmits(['save'])

const weekdayRate = ref(props.pricing.weekday ?? 0)
const weekendRate = ref(props.pricing.weekend ?? 0)
const errorMessage = ref('')

watch(
  () => props.pricing,
  (next) => {
    weekdayRate.value = next.weekday ?? 0
    weekendRate.value = next.weekend ?? 0
    errorMessage.value = ''
  },
)

function handleSubmit() {
  errorMessage.value = ''
  const wd = Number(weekdayRate.value)
  const we = Number(weekendRate.value)
  if (!Number.isInteger(wd) || !Number.isInteger(we) || wd <= 0 || we <= 0) {
    errorMessage.value = 'Tarif hari kerja dan akhir pekan harus bilangan bulat IDR lebih dari 0.'
    return
  }
  emit('save', { weekday: wd, weekend: we })
}
</script>

<template>
  <form class="pricing-form" @submit.prevent="handleSubmit">
    <div class="rate-fields">
      <div class="field">
        <label for="rate-weekday">{{ DAY_TYPE_LABELS.weekday }} (IDR / jam)</label>
        <input id="rate-weekday" v-model.number="weekdayRate" type="number" step="1000" min="1" required />
      </div>

      <div class="field">
        <label for="rate-weekend">{{ DAY_TYPE_LABELS.weekend }} (IDR / jam)</label>
        <input id="rate-weekend" v-model.number="weekendRate" type="number" step="1000" min="1" required />
      </div>
    </div>

    <p v-if="errorMessage" class="field-error" role="alert">{{ errorMessage }}</p>
    <p class="muted-text form-note">
      Perubahan tarif hanya berlaku untuk booking baru. Booking sebelumnya menyimpan snapshot harga masing-masing.
    </p>

    <div>
      <button class="btn btn-primary" type="submit">Simpan Pratinjau Harga</button>
    </div>
  </form>
</template>

<style scoped>
.pricing-form {
  display: grid;
  gap: var(--space-4);
}

.rate-fields {
  display: grid;
  gap: var(--space-4);
}

.field-error {
  color: var(--color-error);
  font-size: 0.875rem;
  font-weight: 500;
}

.form-note {
  font-size: 0.8125rem;
}

@media (min-width: 768px) {
  .rate-fields {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
