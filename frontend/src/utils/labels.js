/**
 * Canonical Indonesian labels and semantic visual tones for API enums.
 * Source: UI/UX spec & business rules.
 */

export const BOOKING_STATUS_META = Object.freeze({
  pending: { label: 'Menunggu Konfirmasi', tone: 'warning' },
  confirmed: { label: 'Dikonfirmasi', tone: 'success' },
  rejected: { label: 'Ditolak', tone: 'error' },
  cancelled: { label: 'Dibatalkan', tone: 'neutral' },
  completed: { label: 'Selesai', tone: 'info' },
})

export const PAYMENT_STATUS_META = Object.freeze({
  unpaid: { label: 'Belum Bayar', tone: 'error' },
  deposit_paid: { label: 'DP Dibayar', tone: 'warning' },
  paid: { label: 'Lunas', tone: 'success' },
})

export const DAY_TYPE_LABELS = Object.freeze({
  weekday: 'Hari Kerja (Sen–Jum)',
  weekend: 'Akhir Pekan (Sab–Min)',
})

export const ROLE_LABELS = Object.freeze({
  customer: 'Pelanggan',
  venue_manager: 'Pengelola Venue',
})

export function getBookingStatusMeta(status) {
  return BOOKING_STATUS_META[status] || { label: String(status || '—'), tone: 'neutral' }
}

export function getPaymentStatusMeta(status) {
  return PAYMENT_STATUS_META[status] || { label: String(status || '—'), tone: 'neutral' }
}
