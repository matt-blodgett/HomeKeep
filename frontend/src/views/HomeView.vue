<script setup lang="ts">
import { useProfile } from '../useProfile'
import MaintenanceView from './maintenance/MaintenanceView.vue'

const { profile, loading, errorMessage, loadProfile } = useProfile()
</script>

<template>
  <q-page padding>
    <h2>Home dashboard</h2>
    <q-banner v-if="loading" rounded role="status">
      <template #avatar><q-spinner color="primary" aria-hidden="true" /></template>
      Checking your session...
    </q-banner>
    <template v-else-if="profile">
      <p>Welcome, {{ profile.display_name }}.</p>
      <MaintenanceView />
    </template>
    <template v-else-if="errorMessage">
      <q-banner class="q-mb-md bg-red-1 text-negative" rounded role="alert">
        {{ errorMessage }}
      </q-banner>
      <q-btn type="button" color="primary" no-caps label="Try again" @click="loadProfile" />
    </template>
  </q-page>
</template>
