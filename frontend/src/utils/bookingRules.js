/**
 * Pure UI helper functions mirroring confirmed business rules (D-006, D-008, D-013, D-015).
 * Authoritative validation and calculations always execute on the FastAPI backend.
 */

export const MAX_BOOKING_HOURS = 4
export const DEFAULT_DEPOSIT_PERCENT = 30

/**
 * Exact whole-rupiah deposit calculation using ROUND_HALF_UP semantics (D-008).
 */
export function calculateDepositHalfUp(totalPrice, depositPercent = DEFAULT_DEPOSIT_PERCENT) {
  const total = Math.trunc(Number(totalPrice))
  const percent = Math.trunc(Number(depositPercent))
  if (!Number.isFinite(total) || total <= 0 || !Number.isFinite(percent) || percent <= 0) {
    return 0
  }
  const scaled = total * percent
  return Math.floor((scaled + 50) / 100)
}

/**
 * Derive simulated payment status from whole-IDR amounts.
 */
export function derivePaymentStatus(amountPaid, depositAmount, totalAmount) {
  const paid = Math.trunc(Number(amountPaid))
  const deposit = Math.trunc(Number(depositAmount))
  const total = Math.trunc(Number(totalAmount))
  if (!Number.isFinite(paid) || paid <= 0) return 'unpaid'
  if (Number.isFinite(total) && paid >= total) return 'paid'
  if (Number.isFinite(deposit) && paid >= deposit) return 'deposit_paid'
  return 'unpaid'
}

/**
 * Validate a whole-hour HH:00 string within 00:00..23:00 (D-006).
 */
export function isWholeHourString(timeValue) {
  return /^(?:[01]\d|2[0-3]):00$/.test(String(timeValue || ''))
}

/**
 * Parse HH:00 string into integer hour (0..23), or null when invalid.
 */
export function parseHour(timeValue) {
  if (!isWholeHourString(timeValue)) return null
  return Number(timeValue.slice(0, 2))
}

/**
 * Given a list of 1-hour slot objects and the currently selected slot indices,
 * compute the next contiguous selection (1..maxHours) after clicking `clickedIndex`.
 */
export function nextContiguousSlotSelection(slots, currentIndices, clickedIndex, maxHours = MAX_BOOKING_HOURS) {
  const clicked = slots[clickedIndex]
  if (!clicked || !clicked.available) return currentIndices

  if (currentIndices.length === 0) {
    return [clickedIndex]
  }

  // Clicking the sole selected slot toggles it off.
  if (currentIndices.length === 1 && currentIndices[0] === clickedIndex) {
    return []
  }

  const start = currentIndices[0]
  const end = currentIndices[currentIndices.length - 1]

  if (clickedIndex === start) return currentIndices.slice(1)
  if (clickedIndex === end) return currentIndices.slice(0, -1)

  const rangeStart = Math.min(start, clickedIndex)
  const rangeEnd = Math.max(end, clickedIndex)
  const spanLength = rangeEnd - rangeStart + 1

  if (spanLength > maxHours) {
    return [clickedIndex]
  }

  const next = []
  for (let i = rangeStart; i <= rangeEnd; i += 1) {
    if (!slots[i] || !slots[i].available) {
      return [clickedIndex]
    }
    next.push(i)
  }
  return next
}

/**
 * Compute occupancy percentage strictly per D-015:
 * (confirmed + completed hours) / available open hours * 100.
 * Pending, rejected, and cancelled are excluded.
 */
export function computeOccupancyPct(bookedHours, availableHours) {
  const available = Number(availableHours)
  if (!Number.isFinite(available) || available <= 0) return null
  const booked = Math.max(0, Number(bookedHours) || 0)
  return Math.round((booked / available) * 1000) / 10
}
