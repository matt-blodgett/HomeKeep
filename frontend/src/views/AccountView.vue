<script setup lang="ts">
import { ref, watch } from 'vue'

import { ApiError, apiClient } from '@/api'
import { profilePath, readProfile, useProfile } from '@/useProfile'

const { profile, loading, errorMessage, loadProfile, goToLogin } = useProfile()
const displayName = ref('')
const busy = ref(false)
const notice = ref('')

watch(profile, (current) => {
  if (current) displayName.value = current.display_name
})

async function saveProfile() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const body = { display_name: displayName.value }
    profile.value = await readProfile(await apiClient.patch(profilePath, body))
    notice.value = 'Profile saved.'
  } catch (error) {
    if (error instanceof ApiError) {
      if (error.responseStatus === 401) {
        await goToLogin()
      } else if (error.responseStatus === 422) {
        errorMessage.value = 'Enter a display name between 1 and 80 characters.'
      } else {
        console.error('HomeKeep profile update failed:', error)
        errorMessage.value = 'Could not save your profile. Please try again.'
      }
    } else {
      console.error('HomeKeep profile update failed:', error)
      errorMessage.value = 'Could not save your profile. Please try again.'
    }
  } finally {
    busy.value = false
  }
}

async function signOut() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    await apiClient.logout()
    await goToLogin()
  } catch (error) {
    if (error instanceof ApiError && error.responseStatus === 401) {
      await goToLogin()
    } else {
      console.error('HomeKeep sign-out failed:', error)
      errorMessage.value = 'Could not sign out. Please try again.'
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <q-page padding aria-labelledby="account-title">
    <h2 id="account-title">Your account</h2>
    <q-banner v-if="loading" rounded role="status">
      <template #avatar><q-spinner color="primary" aria-hidden="true" /></template>
      Checking your session...
    </q-banner>
    <template v-else-if="profile">
      <p><strong>Email:</strong> {{ profile.email }}</p>
      <q-form class="account-form" @submit="saveProfile">
        <q-input for="profile-name" v-model.trim="displayName" label="Display name" outlined stack-label
          autocomplete="nickname" required maxlength="80" :disable="busy" />
        <div class="row q-gutter-sm">
          <q-btn :disable="busy" type="submit" color="primary" no-caps label="Save profile" />
          <q-btn :disable="busy" type="button" color="primary" outline no-caps label="Sign out" @click="signOut" />
        </div>
      </q-form>
      <q-banner v-if="notice" class="q-mt-md bg-green-1 text-primary" rounded role="status">
        {{ notice }}
      </q-banner>
    </template>
    <q-banner v-if="errorMessage" class="q-my-md bg-red-1 text-negative" rounded role="alert">
      {{ errorMessage }}
    </q-banner>
    <q-btn v-if="!loading && !profile && errorMessage" type="button" color="primary" no-caps
      label="Try again" @click="loadProfile" />
  </q-page>
</template>

<style scoped>
.account-form {
  display: grid;
  gap: 1rem;
}
</style>
