/**
 * Vue Router navigation guards for session restoration and role-based UX routing.
 *
 * NOTE: Guards improve UX only. Real authentication, RBAC, and ownership checks
 * are enforced strictly by the FastAPI backend.
 */

export function setupAuthGuards(router, authStore) {
  router.beforeEach(async (to) => {
    if (!authStore.initialized) {
      await authStore.restoreSession()
    }

    if ((to.name === 'login' || to.name === 'register') && authStore.isAuthenticated) {
      return authStore.isManager ? { name: 'manager-dashboard' } : { name: 'home' }
    }

    if (to.meta?.requiresAuth && !authStore.isAuthenticated) {
      return {
        name: 'login',
        query: { redirect: to.fullPath },
      }
    }

    const allowedRoles = to.meta?.roles
    if (Array.isArray(allowedRoles) && allowedRoles.length > 0 && authStore.isAuthenticated) {
      const userRole = authStore.user?.role
      if (!allowedRoles.includes(userRole)) {
        return authStore.isManager ? { name: 'manager-dashboard' } : { name: 'home' }
      }
    }

    return true
  })
}
