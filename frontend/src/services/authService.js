/**
 * Authentication API service wrapping FastAPI `/api/auth/*` endpoints.
 */

import { apiRequest } from './api'

export function registerCustomer({ full_name, email, password }) {
  return apiRequest('/auth/register', {
    method: 'POST',
    body: { full_name, email, password },
  })
}

export function loginUser({ email, password }) {
  return apiRequest('/auth/login', {
    method: 'POST',
    body: { email, password },
  })
}

export function fetchCurrentUser() {
  return apiRequest('/auth/me', {
    method: 'GET',
  })
}
