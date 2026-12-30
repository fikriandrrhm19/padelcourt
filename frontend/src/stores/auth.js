import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { fetchCurrentUser } from '../services/authService'

const ACCESS_TOKEN_KEY = 'padelcourt.access_token'

function readStoredToken() {
  try {
    return window.sessionStorage.getItem(ACCESS_TOKEN_KEY)
  } catch {
    return null
  }
}

function writeStoredToken(value) {
  try {
    if (value) {
      window.sessionStorage.setItem(ACCESS_TOKEN_KEY, value)
    } else {
      window.sessionStorage.removeItem(ACCESS_TOKEN_KEY)
    }
  } catch {
    // Ignore storage quota/privacy errors and keep token in memory only.
  }
}

/**
 * Authentication session store (Decision D-024: sessionStorage for JWT access token).
 *
 * Only the raw access token is persisted in sessionStorage; user profile is always
 * fetched fresh from `/api/auth/me` on app initialization. Backend authorization
 * remains authoritative; role checks here are UX only.
 */
export const useAuthStore = defineStore('auth', () => {
  const token = ref(readStoredToken())
  const user = ref(null)
  const initialized = ref(false)
  const isLoading = ref(false)
  const pendingBookingSelection = ref(null)

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const isCustomer = computed(() => user.value?.role === 'customer')
  const isManager = computed(() => user.value?.role === 'venue_manager')

  function setSession({ accessToken, profile }) {
    token.value = accessToken || null
    user.value = profile || null
    initialized.value = true
    writeStoredToken(token.value)
  }

  function clearSession() {
    token.value = null
    user.value = null
    writeStoredToken(null)
  }

  async function restoreSession() {
    if (initialized.value) return
    const stored = readStoredToken()
    if (!stored) {
      token.value = null
      user.value = null
      initialized.value = true
      return
    }

    token.value = stored
    isLoading.value = true
    try {
      const profile = await fetchCurrentUser()
      user.value = profile
    } catch {
      clearSession()
    } finally {
      isLoading.value = false
      initialized.value = true
    }
  }

  function setPendingBookingSelection(selection) {
    pendingBookingSelection.value = selection || null
  }

  function consumePendingBookingSelection() {
    const current = pendingBookingSelection.value
    pendingBookingSelection.value = null
    return current
  }

  return {
    token,
    user,
    initialized,
    isLoading,
    pendingBookingSelection,
    isAuthenticated,
    isCustomer,
    isManager,
    setSession,
    clearSession,
    restoreSession,
    setPendingBookingSelection,
    consumePendingBookingSelection,
  }
})
