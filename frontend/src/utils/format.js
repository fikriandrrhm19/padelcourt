/**
 * Locale-safe formatting utilities.
 * Money is always whole IDR; business dates/times always use Asia/Jakarta (WIB).
 */

const BUSINESS_TIMEZONE = 'Asia/Jakarta'

const idrFormatter = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

const wibDateFormatter = new Intl.DateTimeFormat('id-ID', {
  timeZone: BUSINESS_TIMEZONE,
  weekday: 'short',
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

const wibTimeFormatter = new Intl.DateTimeFormat('id-ID', {
  timeZone: BUSINESS_TIMEZONE,
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
})

export function formatIdr(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
    return '—'
  }
  return idrFormatter.format(Math.trunc(Number(amount)))
}

export function formatWibDate(isoString) {
  if (!isoString) return '—'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return '—'
  return wibDateFormatter.format(date)
}

export function formatWibTime(isoString) {
  if (!isoString) return '—'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return '—'
  return `${wibTimeFormatter.format(date)} WIB`
}

export function formatWibTimeRange(startIso, endIso) {
  if (!startIso || !endIso) return '—'
  const start = new Date(startIso)
  const end = new Date(endIso)
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) return '—'
  return `${wibTimeFormatter.format(start)}–${wibTimeFormatter.format(end)} WIB`
}
