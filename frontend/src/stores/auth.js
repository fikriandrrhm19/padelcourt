import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

/**
 * Authentication session store (Phase 1 foundation skeleton).
 *
 * NOTE (D-024 pending confirmation):
 * Token is kept in memory only until the JWT persistence strategy
 * (localStorage vs. sessionStorage vs. HttpOnly cookie) is confirmed.
 * Backend authorization remains authoritative; role checks here are UX only.
 */
export const useAuthStore = defineStore('auth', () => {
  const token = ref(null)
  const user = ref(null)
  const pendingBookingSelection = ref(null)

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const isCustomer = computed(() => user.value?.role === 'customer')
  const isManager = computed(() => user.value?.role === 'venue_manager')

  function setSession({ accessToken, profile }) {
    token.value = accessToken || null
    user.value = profile || null
  }

  function clearSession() {
    token.value = null
    user.value = null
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
    pendingBookingSelection,
    isAuthenticated,
    isCustomer,
    isManager,
    setSession,
    clearSession,
    setPendingBookingSelection,
    consumePendingBookingSelection,
  }
})
