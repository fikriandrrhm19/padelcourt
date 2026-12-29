<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import PublicLayout from './layouts/PublicLayout.vue'
import ManagerLayout from './layouts/ManagerLayout.vue'

const route = useRoute()

const activeLayout = computed(() => {
  return route.meta.layout === 'manager' ? ManagerLayout : PublicLayout
})
</script>

<template>
  <component :is="activeLayout">
    <RouterView />
  </component>
</template>
