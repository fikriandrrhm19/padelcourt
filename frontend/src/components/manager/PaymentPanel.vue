<script setup>
import { computed, ref, watch } from 'vue'
import PriceText from '../common/PriceText.vue'
import StatusBadge from '../common/StatusBadge.vue'
import { derivePaymentStatus } from '../../utils/bookingRules'

const props = defineProps({
  payment: {
    type: Object,
    required: true,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['save'])

const amountInput = ref(props.payment.amount_paid ?? 0)
const noteInput = ref(props.payment.payment_note || '')
const validationError = ref('')

watch(
  () => props.payment,
  (next) => {
    amountInput.value = next.amount_paid ?? 0
    noteInput.value = next.payment_note || ''
    validationError.value = ''
  },
)

const numericAmount = computed(() => Number(amountInput.value))
const derivedPreview = computed(() =>
  derivePaymentStatus(numericAmount.value, props.payment.deposit_amount, props.payment.total_amount),
)

function handleSubmit() {
  validationError.value = ''
  if (!Number.isInteger(numericAmount.value)) {
    validationError.value = 'Jumlah bayar harus berupa bilangan bulat IDR tanpa desimal.'
    return
  }
  if (numericAmount.value < 0) {
    validationError.value = 'Jumlah bayar tidak boleh negatif.'
    return
  }
  if (numericAmount.value > props.payment.total_amount) {
    validationError.value = 'Jumlah bayar tidak boleh melebihi total tagihan booking.'
    return
  }
  emit('save', {
    amount_paid: numericAmount.value,
    payment_note: noteInput.value.trim() || null,
  })
}
</script>

<template>
  <form class="payment-panel" @submit.prevent="handleSubmit">
    <div class="panel-header">
      <h3 class="panel-title">Pembayaran Simulasi (Kumulatif)</h3>
      <StatusBadge type="payment" :status="derivedPreview" />
    </div>

    <dl class="money-grid">
      <div>
        <dt class="muted-text">Total Tagihan</dt>
        <dd><PriceText :amount="payment.total_amount" /></dd>
      </div>
      <div>
        <dt class="muted-text">Minimal DP (30%)</dt>
        <dd><PriceText :amount="payment.deposit_amount" /></dd>
      </div>
      <div>
        <dt class="muted-text">Tercatat Saat Ini</dt>
        <dd><PriceText :amount="payment.amount_paid" /></dd>
      </div>
    </dl>

    <div class="field">
      <label for="cumulative-amount-paid">Total Jumlah Diterima Kumulatif (IDR)</label>
      <input
        id="cumulative-amount-paid"
        v-model.number="amountInput"
        type="number"
        step="1"
        min="0"
        :max="payment.total_amount"
        :disabled="disabled"
      />
    </div>

    <div class="field">
      <label for="payment-note">Catatan Pembayaran (opsional)</label>
      <input
        id="payment-note"
        v-model="noteInput"
        type="text"
        maxlength="240"
        placeholder="Contoh: Transfer DP simulasi"
        :disabled="disabled"
      />
    </div>

    <p v-if="validationError" class="field-error" role="alert">{{ validationError }}</p>

    <p class="sim-note muted-text">
      Tidak terhubung ke payment gateway. Status (<em>Belum Bayar / DP Dibayar / Lunas</em>)
      dihitung ulang oleh backend dari total kumulatif.
    </p>

    <button class="btn btn-primary" type="submit" :disabled="disabled">
      Simpan Pratinjau Pembayaran
    </button>
  </form>
</template>

<style scoped>
.payment-panel {
  display: grid;
  gap: var(--space-4);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}

.panel-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}

.panel-title {
  font-size: 1rem;
}

.money-grid {
  display: grid;
  gap: var(--space-3);
  margin: 0;
}

.money-grid dt {
  font-size: 0.75rem;
}

.money-grid dd {
  margin: 0;
}

.field-error {
  color: var(--color-error);
  font-size: 0.875rem;
  font-weight: 500;
}

.sim-note {
  font-size: 0.8125rem;
}

@media (min-width: 768px) {
  .money-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}
</style>
