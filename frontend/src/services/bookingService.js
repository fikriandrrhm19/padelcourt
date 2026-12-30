/**
 * Customer booking API service wrapping FastAPI `/api/bookings/*` endpoints.
 */

import { apiRequest } from './api'

export function createBooking({ court_id, start_at, duration_hours }) {
  return apiRequest('/bookings', {
    method: 'POST',
    body: { court_id, start_at, duration_hours },
  })
}

export function listMyBookings(query = {}) {
  return apiRequest('/bookings/me', {
    method: 'GET',
    query,
  })
}

export function getBookingDetail(bookingId) {
  return apiRequest(`/bookings/${bookingId}`, {
    method: 'GET',
  })
}

export function cancelBooking(bookingId, cancellation_note = null) {
  const body = cancellation_note ? { cancellation_note } : undefined
  return apiRequest(`/bookings/${bookingId}/cancel`, {
    method: 'PATCH',
    body,
  })
}
