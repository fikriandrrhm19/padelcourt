<script setup>
import { computed } from 'vue'
import PriceText from '../common/PriceText.vue'
import { calculateDepositHalfUp, DEFAULT_DEPOSIT_PERCENT } from '../../utils/bookingRules'
import { DAY_TYPE_LABELS } from '../../utils/labels'

const props = defineProps({
  venueName: { type: String, required: true },
  courtName: { type: String, required: true },
  localDate: { type: String, required: true },
  dayType: { type: String, default: 'weekday' },
  hourlyRate: { type: Number, default: 0 },
  startLabel: { type: String, default: '' },
  endLabel: { type: String, default: '' },
  durationHours: { type: Number, default: 0 },
  submitting: { type: Boolean, default: false },
})

const emit = defineEmits(['submit'])

const isReady = computed(() => props.durationHours >= 1 && props.durationHours <= 4)
const totalPrice = computed(() => props.hourlyRate * props.durationHours)
const depositAmount = computed(() => calculateDepositHalfUp(totalPrice.value, DEFAULT_DEPOSIT_PERCENT))
</script>

<template>
  <aside class="surface-card summary-card" aria-labelledby="booking-summary-title">
    <h2 id="booking-summary-title" class="summary-title">Ringkasan Booking</h2>

    <dl class="summary-list">
      <div>
        <dt class="muted-text">Venue</dt>
        <dd>{{ venueName }}</dd>
      </div>
      <div>
        <dt class="muted-text">Lapangan</dt>
        <dd>{{ courtName }}</dd>
      </div>
      <div>
        <dt class="muted-text">Tanggal (WIB)</dt>
        <dd>{{ localDate || '-' }}</dd>
      </div>
      <div>
        <dt class="muted-text">Kategori Tarif</dt>
        <dd>{{ DAY_TYPE_LABELS[dayType] || dayType }}</dd>
      </div>
      <div>
        <dt class="muted-text">Waktu</dt>
        <dd>{{ isReady ? `${startLabel}-${endLabel} WIB (${durationHours} jam)` : 'Pilih 1-4 jam' }}</dd>
      </div>
      <div>
        <dt class="muted-text">Tarif / Jam</dt>
        <dd><PriceText :amount="hourlyRate" /></dd>
      </div>
    </dl>

    <div class="totals-box">
      <div class="total-row">
        <span>Total Estimasi</span>
        <PriceText :amount="isReady ? totalPrice : null" />
      </div>
      <div class="total-row muted-text deposit-row">
        <span>DP ({{ DEFAULT_DEPOSIT_PERCENT }}%, dibulatkan)</span>
        <PriceText :amount="isReady ? depositAmount : null" />
      </div>
    </div>

    <p class="approval-note">
      Pengajuan baru berstatus <strong>Menunggu Konfirmasi</strong> hingga disetujui pengelola venue.
      Pembayaran bersifat simulasi manual - tidak ada payment gateway. Total final selalu dihitung ulang oleh server.
    </p>

    <button
      class="btn btn-primary submit-btn"
      type="button"
      :disabled="!isReady || submitting"
      @click="emit('submit')"
    >
      {{ submitting ? 'Memproses...' : 'Lanjutkan Pengajuan (Pratinjau UI)' }}
    </button>
  </aside>
</template>

<style scoped>
.summary-card {
  display: grid;
  gap: var(--space-4);
  align-content: start;
}

.summary-title {
  font-size: 1.125rem;
}

.summary-list {
  display: grid;
  gap: var(--space-3);
  margin: 0;
}

.summary-list dt {
  font-size: 0.78rem;
}

.summary-list dd {
  margin: 0;
  font-weight: 600;
  font-size: 0.9375rem;
}

.totals-box {
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border);
  display: grid;
  gap: var(--space-2);
}

.total-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  font-weight: 600;
}

.deposit-row {
  font-size: 0.875rem;
  font-weight: 500;
}

.approval-note {
  padding: var(--space-3);
  border-radius: var(--radius-sm);
  background-color: var(--color-surface-muted);
  border: 1px solid var(--color-concrete);
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
}

.submit-btn {
  width: 100%;
}
</style>
