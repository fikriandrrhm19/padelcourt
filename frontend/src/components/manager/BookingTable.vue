<script setup>
import StatusBadge from '../common/StatusBadge.vue'
import PriceText from '../common/PriceText.vue'
import { formatWibDate, formatWibTimeRange } from '../../utils/format'

defineProps({
  bookings: {
    type: Array,
    default: () => [],
  },
  selectedId: {
    type: Number,
    default: null,
  },
})

const emit = defineEmits(['select'])
</script>

<template>
  <div class="booking-table-shell">
    <!-- Desktop table -->
    <div class="table-wrap surface-card">
      <table class="data-table">
        <thead>
          <tr>
            <th scope="col">Kode</th>
            <th scope="col">Pelanggan</th>
            <th scope="col">Lapangan</th>
            <th scope="col">Jadwal (WIB)</th>
            <th scope="col">Total</th>
            <th scope="col">Status</th>
            <th scope="col">Pembayaran</th>
            <th scope="col">Aksi</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="booking in bookings"
            :key="booking.id"
            :class="{ 'row-selected': booking.id === selectedId }"
          >
            <td class="mono">{{ booking.booking_code }}</td>
            <td>{{ booking.customer_name }}</td>
            <td>{{ booking.court_name }}</td>
            <td>
              <div>{{ formatWibDate(booking.start_at) }}</div>
              <div class="muted-text sub-text">{{ formatWibTimeRange(booking.start_at, booking.end_at) }}</div>
            </td>
            <td><PriceText :amount="booking.total_price" /></td>
            <td><StatusBadge type="booking" :status="booking.status" /></td>
            <td>
              <StatusBadge
                v-if="booking.payment"
                type="payment"
                :status="booking.payment.status"
              />
              <span v-else class="muted-text">—</span>
            </td>
            <td>
              <button class="btn btn-secondary action-btn" type="button" @click="emit('select', booking)">
                Kelola
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Mobile cards (< 768px) -->
    <div class="card-list">
      <article
        v-for="booking in bookings"
        :key="`m-${booking.id}`"
        class="surface-card booking-card"
        :class="{ 'row-selected': booking.id === selectedId }"
      >
        <header class="card-head">
          <span class="mono">{{ booking.booking_code }}</span>
          <StatusBadge type="booking" :status="booking.status" />
        </header>
        <p class="card-title">{{ booking.court_name }}</p>
        <p class="muted-text sub-text">{{ booking.customer_name }}</p>
        <p class="sub-text">
          {{ formatWibDate(booking.start_at) }} &middot; {{ formatWibTimeRange(booking.start_at, booking.end_at) }}
        </p>
        <footer class="card-foot">
          <div class="foot-money">
            <PriceText :amount="booking.total_price" />
            <StatusBadge
              v-if="booking.payment"
              type="payment"
              :status="booking.payment.status"
            />
          </div>
          <button class="btn btn-secondary action-btn" type="button" @click="emit('select', booking)">
            Kelola
          </button>
        </footer>
      </article>
    </div>
  </div>
</template>

<style scoped>
.table-wrap {
  display: none;
  padding: 0;
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}

.data-table th,
.data-table td {
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--color-concrete);
  text-align: left;
  vertical-align: middle;
}

.data-table th {
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--color-text-secondary);
  background-color: var(--color-surface-muted);
}

.data-table tr:last-child td {
  border-bottom: 0;
}

.row-selected {
  background-color: var(--color-surface-muted);
}

.mono {
  font-variant-numeric: tabular-nums;
  font-weight: 700;
  font-size: 0.8125rem;
}

.sub-text {
  font-size: 0.8125rem;
}

.action-btn {
  padding: 0.35rem 0.8rem;
  font-size: 0.8125rem;
}

.card-list {
  display: grid;
  gap: var(--space-3);
}

.booking-card {
  display: grid;
  gap: var(--space-2);
}

.card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}

.card-title {
  font-weight: 600;
}

.card-foot {
  margin-top: var(--space-2);
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-concrete);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.foot-money {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}

@media (min-width: 768px) {
  .table-wrap {
    display: block;
  }

  .card-list {
    display: none;
  }
}
</style>
