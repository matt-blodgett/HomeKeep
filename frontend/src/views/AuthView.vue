<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { ApiError, apiRequest, tokenStorageKey } from '../api'
import { profilePath } from '../useProfile'

const props = defineProps<{ page: 'login' | 'signup' | 'logout' }>()
const router = useRouter()
const displayName = ref('')
const email = ref('')
const password = ref('')
const checkingSession = ref(true)
const busy = ref(false)
const errorMessage = ref('')
const signupPasswordRules = [(value: string) => value.length >= 12 || 'Use at least 12 characters.']
let active = true

async function signOut() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''
  try {
    await apiRequest('/api/auth/logout', { method: 'POST', session: 'logout' })
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      await router.replace({ name: 'login' })
    } else {
      console.error('HomeKeep sign-out failed:', error)
      await router.replace({ name: 'login' })
    }
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  if (props.page === 'logout') {
    await signOut()
    await router.replace({ name: 'login' })
    return
  }
  try {
    if (window.localStorage.getItem(tokenStorageKey)) {
      await apiRequest(profilePath)
      if (active) await router.replace({ name: 'home' })
    }
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 401)) {
      console.error('HomeKeep session check failed:', error)
      errorMessage.value = 'Could not check your session. Please try again.'
    }
  } finally {
    checkingSession.value = false
  }
})

onUnmounted(() => {
  active = false
})

async function submitCredentials() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''
  const credentials = { email: email.value, password: password.value }
  try {
    const response = await apiRequest(`/api/auth/${props.page}`, {
      method: 'POST',
      body: props.page === 'signup' ? { ...credentials, display_name: displayName.value } : credentials,
      session: 'credentials',
    })
    const result: unknown = await response.json()
    if (
      typeof result !== 'object' ||
      result === null ||
      !('token_type' in result) ||
      result.token_type !== 'bearer' ||
      !('access_token' in result) ||
      typeof result.access_token !== 'string' ||
      !result.access_token
    ) {
      throw new Error('Unexpected sign-in response')
    }
    if (active) {
      window.localStorage.setItem(tokenStorageKey, result.access_token)
      await router.replace({ name: 'home' })
    }
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      errorMessage.value = 'Email or password is incorrect.'
    } else if (error instanceof ApiError && error.status === 409) {
      errorMessage.value = 'An account already uses this email. Sign in instead.'
    } else if (error instanceof ApiError && error.status === 422) {
      errorMessage.value = 'Check that your email and the other fields are valid.'
    } else {
      console.error('HomeKeep sign-in request failed:', error)
      errorMessage.value = 'Could not connect to your account. Please try again.'
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <q-page padding aria-labelledby="auth-title">

    <div v-if="page === 'logout'">
      <p>Logging out...</p>
    </div>

    <div v-else>
    <h2 id="auth-title">{{ page === 'signup' ? 'Sign up' : 'Sign in' }}</h2>
    <q-banner v-if="checkingSession" rounded role="status">
      <template #avatar><q-spinner color="primary" aria-hidden="true" /></template>
      Checking your session...
    </q-banner>
    <q-form v-else class="auth-form" @submit="submitCredentials">
      <q-input v-if="page === 'signup'" for="display-name" v-model.trim="displayName" label="Display name"
        outlined stack-label autocomplete="nickname" required maxlength="80" :disable="busy" />
      <q-input for="email" v-model.trim="email" label="Email" outlined stack-label
        type="email" autocomplete="username" required :disable="busy" />
      <q-input for="password" v-model="password" label="Password" outlined stack-label
        type="password" required maxlength="128" :disable="busy"
        :bottom-slots="page === 'signup'"
        :rules="page === 'signup' ? signupPasswordRules : undefined" lazy-rules="ondemand"
        :aria-describedby="page === 'signup' ? 'password-hint' : undefined"
        :autocomplete="page === 'signup' ? 'new-password' : 'current-password'"
        :minlength="page === 'signup' ? 12 : undefined">
        <template v-if="page === 'signup'" #hint>
          <span id="password-hint">Use at least 12 characters.</span>
        </template>
      </q-input>
      <q-btn :disable="busy" class="form-submit" type="submit" color="primary" no-caps
        :label="page === 'signup' ? 'Create account' : 'Sign in'" />
    </q-form>
    <q-banner v-if="errorMessage" class="q-my-md bg-red-1 text-negative" rounded role="alert">
      {{ errorMessage }}
    </q-banner>
    <p v-if="page === 'signup'" class="q-mt-md">
      Already have an account? <q-btn :to="{ name: 'login' }" color="primary" flat no-caps label="Sign in" />
    </p>
    <p v-else class="q-mt-md">
      New to HomeKeep? <q-btn :to="{ name: 'signup' }" color="primary" flat no-caps label="Create an account" />
    </p>
    </div>

  </q-page>
</template>

<style scoped>
.auth-form {
  display: grid;
  gap: 1rem;
}

.form-submit {
  justify-self: start;
}
</style>
