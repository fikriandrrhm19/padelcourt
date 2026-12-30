/**
 * Public venue, court, and availability API service.
 */

import { apiRequest } from './api'

export function listVenues(query = {}) {
  return apiRequest('/venues', { method: 'GET', query })
}

export function getVenueDetail(venueId) {
  return apiRequest(`/venues/${venueId}`, { method: 'GET' })
}

export function listVenueCourts(venueId) {
  return apiRequest(`/venues/${venueId}/courts`, { method: 'GET' })
}

export function getCourtDetail(courtId) {
  return apiRequest(`/courts/${courtId}`, { method: 'GET' })
}

export function getCourtAvailability(courtId, { date, duration_hours = 1 }) {
  return apiRequest(`/courts/${courtId}/availability`, {
    method: 'GET',
    query: { date, duration_hours },
  })
}
