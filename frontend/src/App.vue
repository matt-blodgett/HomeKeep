<script setup lang="ts">
import { onMounted, ref } from 'vue'

import AccountView from './AccountView.vue'

const page = window.location.pathname.replace(/^\/|\/+$/g, '')
const accountPage = page === 'app' || page === 'login' || page === 'signup' ? page : null
const apiStatus = ref<'checking' | 'connected' | 'unavailable'>('checking')
const apiVersion = ref<string>()

onMounted(async () => {
  if (accountPage) return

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

onMounted(async () => {
  try {
    const response = await fetch('/api/version')
    if (!response.ok) {
      throw new Error(`Version request returned HTTP ${response.status}`)
    }

    const result: unknown = await response.json()
    if (
      typeof result !== 'object' ||
      result === null ||
      !('version' in result) ||
      typeof result.version !== 'string' ||
      !result.version.trim()
    ) {
      throw new Error('Unexpected version response')
    }

    apiVersion.value = result.version.trim()
  } catch (error) {
    console.error('HomeKeep API version request failed:', error)
  }
})
</script>

<template>
  <main>
    <header>
      <h1><a v-if="accountPage" href="/">HomeKeep</a><template v-else>HomeKeep</template></h1>
      <small v-if="apiVersion" class="version" title="API version">v{{ apiVersion }}</small>
    </header>
    <AccountView v-if="accountPage" :page="accountPage" />
    <template v-else>
      <p>Your home, organized.</p>
      <nav aria-label="Account">
        <a href="/login">Sign in</a>
        <a href="/signup">Create an account</a>
      </nav>
      <p role="status">
        <template v-if="apiStatus === 'checking'">Checking the API connection...</template>
        <template v-else-if="apiStatus === 'connected'">API connected.</template>
        <template v-else>Could not reach the API. Check that the backend is running, then reload.</template>
      </p>
    </template>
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

header {
  display: flex;
  flex-wrap: wrap-reverse;
  gap: 0.5rem 1rem;
}

h1 {
  margin: 0;
  font-size: clamp(2.5rem, 8vw, 4rem);
  line-height: 1.1;
}

h1 a {
  color: inherit;
  text-decoration: none;
}

nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
}

a {
  color: #28553b;
}

.version {
  margin-inline-start: auto;
  color: #526257;
}
</style>
