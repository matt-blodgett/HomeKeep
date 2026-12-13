<script setup lang="ts">
import { onMounted, ref } from 'vue'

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
  <main>
    <h1>HomeKeep</h1>
    <p>Your home, organized.</p>
    <p role="status">
      <template v-if="apiStatus === 'checking'">Checking the API connection...</template>
      <template v-else-if="apiStatus === 'connected'">API connected.</template>
      <template v-else>Could not reach the API. Check that the backend is running, then reload.</template>
    </p>
  </main>
</template>

<style>
body {
  margin: 0;
  background: #f3f5f2;
  color: #23322a;
  font: 1rem/1.5 system-ui, sans-serif;
}

main {
  box-sizing: border-box;
  width: min(38rem, calc(100% - 2rem));
  margin: clamp(2rem, 12vh, 7rem) auto;
  padding: clamp(1.5rem, 5vw, 3rem);
  border: 1px solid #d5ded6;
  border-radius: 1rem;
  background: white;
}

h1 {
  margin: 0;
  font-size: clamp(2.5rem, 8vw, 4rem);
  line-height: 1.1;
}
</style>
