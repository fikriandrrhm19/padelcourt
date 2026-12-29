/**
 * Centralized HTTP client wrapper for the FastAPI REST API.
 * Keeps base URL, Bearer header, JSON parsing, and error normalization in one place.
 */

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

let tokenProvider = () => null
let unauthorizedHandler = () => {}

export function configureApiClient({ getToken, onUnauthorized }) {
  if (typeof getToken === 'function') tokenProvider = getToken
  if (typeof onUnauthorized === 'function') unauthorizedHandler = onUnauthorized
}

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'NETWORK_ERROR', errors = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.errors = errors
  }
}

export async function apiRequest(path, options = {}) {
  const { method = 'GET', body, headers = {}, query } = options
  const url = buildUrl(path, query)
  const requestHeaders = { Accept: 'application/json', ...headers }

  const token = tokenProvider()
  if (token) {
    requestHeaders.Authorization = `Bearer ${token}`
  }

  let serializedBody
  if (body !== undefined) {
    requestHeaders['Content-Type'] = 'application/json'
    serializedBody = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(url, { method, headers: requestHeaders, body: serializedBody })
  } catch {
    throw new ApiError('Tidak dapat terhubung ke server. Periksa koneksi Anda.', {
      status: 0,
      code: 'NETWORK_ERROR',
    })
  }

  const payload = await parseResponseBody(response)

  if (!response.ok) {
    if (response.status === 401) {
      unauthorizedHandler()
    }
    throw new ApiError(extractMessage(payload, response.status), {
      status: response.status,
      code: payload?.code || `HTTP_${response.status}`,
      errors: Array.isArray(payload?.errors) ? payload.errors : null,
    })
  }

  return payload
}

function buildUrl(path, query) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const base = `${API_BASE_URL}${normalizedPath}`
  if (!query) return base

  const params = new URLSearchParams()
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      params.set(key, String(value))
    }
  })

  const qs = params.toString()
  return qs ? `${base}?${qs}` : base
}

async function parseResponseBody(response) {
  if (response.status === 204) return null
  const contentType = response.headers.get('content-type') || ''
  if (!contentType.includes('application/json')) return null
  try {
    return await response.json()
  } catch {
    return null
  }
}

function extractMessage(payload, status) {
  if (typeof payload?.detail === 'string' && payload.detail.trim()) {
    return payload.detail
  }
  if (status === 401) return 'Sesi tidak valid atau sudah berakhir. Silakan masuk kembali.'
  if (status === 403) return 'Anda tidak memiliki akses untuk tindakan ini.'
  if (status === 404) return 'Data tidak ditemukan.'
  if (status === 409) return 'Permintaan bertentangan dengan data saat ini.'
  if (status === 429) return 'Terlalu banyak percobaan. Silakan tunggu beberapa saat.'
  return 'Terjadi kesalahan saat memproses permintaan.'
}
