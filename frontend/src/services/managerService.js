/**
 * Venue manager API service wrapping FastAPI `/api/manager/*` endpoints.
 */

import { apiRequest } from './api'

// Dashboard & analytics
export function getDashboardSummary(query = {}) {
  return apiRequest('/manager/dashboard/summary', { method: 'GET', query })
}

export function getDashboardOccupancy(query = {}) {
  return apiRequest('/manager/dashboard/occupancy', { method: 'GET', query })
}

// Bookings & simulated payments
export function listManagerBookings(query = {}) {
  return apiRequest('/manager/bookings', { method: 'GET', query })
}

export function updateManagerBookingStatus(bookingId, { status, cancellation_note = null }) {
  const body = cancellation_note !== null ? { status, cancellation_note } : { status }
  return apiRequest(`/manager/bookings/${bookingId}/status`, { method: 'PATCH', body })
}

export function updateManagerBookingPayment(bookingId, { amount_paid, payment_note = null }) {
  const body = payment_note !== null ? { amount_paid, payment_note } : { amount_paid }
  return apiRequest(`/manager/bookings/${bookingId}/payment`, { method: 'PATCH', body })
}

// Venues
export function listManagerVenues() {
  return apiRequest('/manager/venues', { method: 'GET' })
}

export function updateManagerVenue(venueId, payload) {
  return apiRequest(`/manager/venues/${venueId}`, { method: 'PATCH', body: payload })
}

// Courts
export function listManagerVenueCourts(venueId) {
  return apiRequest(`/manager/venues/${venueId}/courts`, { method: 'GET' })
}

export function createManagerCourt(venueId, payload) {
  return apiRequest(`/manager/venues/${venueId}/courts`, { method: 'POST', body: payload })
}

export function updateManagerCourt(courtId, payload) {
  return apiRequest(`/manager/courts/${courtId}`, { method: 'PATCH', body: payload })
}

export function deleteManagerCourt(courtId) {
  return apiRequest(`/manager/courts/${courtId}`, { method: 'DELETE' })
}

// Pricing & operating hours
export function getCourtPricing(courtId) {
  return apiRequest(`/manager/courts/${courtId}/pricing`, { method: 'GET' })
}

export function replaceCourtPricing(courtId, items) {
  return apiRequest(`/manager/courts/${courtId}/pricing`, { method: 'PUT', body: items })
}

export function getCourtOperatingHours(courtId) {
  return apiRequest(`/manager/courts/${courtId}/operating-hours`, { method: 'GET' })
}

export function replaceCourtOperatingHours(courtId, items) {
  return apiRequest(`/manager/courts/${courtId}/operating-hours`, {
    method: 'PUT',
    body: items,
  })
}
