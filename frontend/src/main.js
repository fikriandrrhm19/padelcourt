import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { setupAuthGuards } from './router/guards'
import { configureApiClient } from './services/api'
import { useAuthStore } from './stores/auth'
import './styles/tokens.css'
import './styles/base.css'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)

const authStore = useAuthStore(pinia)
configureApiClient({
  getToken: () => authStore.token,
  onUnauthorized: () => {
    authStore.clearSession()
    const current = router.currentRoute.value
    if (current?.meta?.requiresAuth && current.name !== 'login') {
      router.push({ name: 'login', query: { redirect: current.fullPath } })
    }
  },
})

setupAuthGuards(router, authStore)
app.use(router)

app.mount('#app')
