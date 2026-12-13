<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

const apiStatus = ref<'checking' | 'connected' | 'unavailable'>('checking')

onMounted(async () => {
  try {
    const response = await fetch('/api/health')
    if (!response.ok) {
      throw new Error(`Health check returned HTTP ${response.status}`)
    }

    const health: unknown = await response.json()
    if (
      typeof health !== 'object' ||
      health === null ||
      !('status' in health) ||
      health.status !== 'ok'
    ) {
      throw new Error('Unexpected health check response')
    }

    apiStatus.value = 'connected'
  } catch (error) {
    console.error('HomeKeep API health check failed:', error)
    apiStatus.value = 'unavailable'
  }
})
</script>

<template>
  <q-page>
    <p>Your home, organized.</p>
    <nav aria-label="Account">
      <RouterLink :to="{ name: 'login' }">Sign in</RouterLink>
      <RouterLink :to="{ name: 'signup' }">Create an account</RouterLink>
    </nav>
    <p role="status">
      <template v-if="apiStatus === 'checking'">Checking the API connection...</template>
      <template v-else-if="apiStatus === 'connected'">API connected.</template>
      <template v-else>Could not reach the API. Check that the backend is running, then reload.</template>
    </p>
  </q-page>
</template>
