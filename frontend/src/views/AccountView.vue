<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { ApiError, apiRequest, tokenStorageKey } from '../api'
// import MaintenanceView from './MaintenanceView.vue'

const props = defineProps<{ page: 'login' | 'signup' | 'app' }>()
const router = useRouter()
let active = true

type AuthEndpoint = 'profile' | 'login' | 'signup' | 'logout'

interface Profile {
  display_name: string
  email: string
}

const profile = ref<Profile>()
const displayName = ref('')
const email = ref('')
const password = ref('')
const checkingProfile = ref(true)
const busy = ref(false)
const errorMessage = ref('')
// const notice = ref('')
const signupPasswordRules = [(value: string) => value.length >= 12 || 'Use at least 12 characters.']

function authRequest(path: AuthEndpoint, method = 'GET', body?: object): Promise<Response> {
  return apiRequest(`/api/auth/${path}`, {
    method,
    body,
    session: path === 'profile' ? 'protected' : path === 'logout' ? 'logout' : 'credentials',
  })
}

async function storeToken(response: Response) {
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
  if (active) window.localStorage.setItem(tokenStorageKey, result.access_token)
}

async function setProfile(response: Response) {
  const result: unknown = await response.json()
  if (
    typeof result !== 'object' ||
    result === null ||
    !('email' in result) ||
    typeof result.email !== 'string' ||
    !('display_name' in result) ||
    typeof result.display_name !== 'string'
  ) {
    throw new Error('Unexpected profile response')
  }

  profile.value = { display_name: result.display_name, email: result.email }
  displayName.value = result.display_name
}

function isAuthError(error: unknown, status: number) {
  return error instanceof ApiError && error.status === status
}

function showRequestError(error: unknown, message: string) {
  console.error('HomeKeep account request failed:', error)
  errorMessage.value = message
}

async function redirectTo(page: 'login' | 'home') {
  if (active) await router.replace({ name: page })
}

async function loadProfile() {
  checkingProfile.value = true
  errorMessage.value = ''
  try {
    const response = await authRequest('profile')
    if (props.page === 'app') {
      await setProfile(response)
    } else {
      await redirectTo('home')
    }
  } catch (error) {
    if (isAuthError(error, 401)) {
      if (props.page === 'app') await redirectTo('login')
    } else {
      showRequestError(error, 'Could not check your session. Please try again.')
    }
  } finally {
    checkingProfile.value = false
  }
}

function refreshRestoredDashboard(event: PageTransitionEvent) {
  if (event.persisted) window.location.reload()
}

function refreshChangedSession(event: StorageEvent) {
  if (event.storageArea === window.localStorage && (event.key === tokenStorageKey || event.key === null)) {
    window.location.reload()
  }
}

onMounted(() => {
  if (props.page === 'app') {
    window.addEventListener('pageshow', refreshRestoredDashboard)
    window.addEventListener('storage', refreshChangedSession)
  }
  void loadProfile()
})

onUnmounted(() => {
  active = false
  window.removeEventListener('pageshow', refreshRestoredDashboard)
  window.removeEventListener('storage', refreshChangedSession)
})

async function submitCredentials() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''
  const credentials = { email: email.value, password: password.value }
  try {
    const response = props.page === 'signup'
      ? await authRequest('signup', 'POST', { ...credentials, display_name: displayName.value })
      : await authRequest('login', 'POST', credentials)
    await storeToken(response)
    await redirectTo('home')
  } catch (error) {
    if (isAuthError(error, 401)) {
      errorMessage.value = 'Email or password is incorrect.'
    } else if (isAuthError(error, 409)) {
      errorMessage.value = 'An account already uses this email. Sign in instead.'
    } else if (isAuthError(error, 422)) {
      errorMessage.value = 'Check that your email and the other fields are valid.'
    } else {
      showRequestError(error, 'Could not connect to your account. Please try again.')
    }
    busy.value = false
  }
}

// async function saveProfile() {
//   if (busy.value) return
//   busy.value = true
//   errorMessage.value = ''
//   notice.value = ''
//   try {
//     await setProfile(await authRequest('profile', 'PATCH', { display_name: displayName.value }))
//     notice.value = 'Profile saved.'
//   } catch (error) {
//     if (isAuthError(error, 401)) {
//       await redirectTo('login')
//     } else if (isAuthError(error, 422)) {
//       errorMessage.value = 'Enter a display name between 1 and 80 characters.'
//     } else {
//       showRequestError(error, 'Could not save your profile. Please try again.')
//     }
//   } finally {
//     busy.value = false
//   }
// }

// async function signOut() {
//   if (busy.value) return
//   busy.value = true
//   errorMessage.value = ''
//   notice.value = ''
//   try {
//     await authRequest('logout', 'POST')
//     await redirectTo('login')
//   } catch (error) {
//     if (isAuthError(error, 401)) {
//       await redirectTo('login')
//     } else {
//       showRequestError(error, 'Could not sign out. Please try again.')
//       busy.value = false
//     }
//   }
// }
</script>

<template>
  <section aria-labelledby="account-title">
    <h2 id="account-title">{{ page === 'signup' ? 'Create an account' : 'Sign in' }}</h2>
    <q-banner v-if="checkingProfile" class="account-message" rounded role="status">
      <template #avatar><q-spinner color="primary" aria-hidden="true" /></template>
      Checking your session...
    </q-banner>
    <q-form v-else class="account-form" @submit="submitCredentials">
      <q-input v-if="page === 'signup'" for="display-name" v-model.trim="displayName" label="Display name"
        outlined stack-label autocomplete="nickname" required maxlength="80" />
      <q-input for="email" v-model.trim="email" label="Email" outlined stack-label
        type="email" autocomplete="username" required />
      <q-input for="password" v-model="password" label="Password" outlined stack-label
        type="password" required maxlength="128"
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
    <q-banner v-if="errorMessage" class="account-message bg-red-1 text-negative" rounded role="alert">
      {{ errorMessage }}
    </q-banner>
    <p v-if="page === 'signup'">
      Already have an account? <q-btn :to="{ name: 'login' }" color="primary" flat no-caps label="Sign in" />
    </p>
    <p v-else>
      New to HomeKeep? <q-btn :to="{ name: 'signup' }" color="primary" flat no-caps label="Create an account" />
    </p>
  </section>
</template>

<style scoped>
.account-form {
  display: grid;
  gap: 1rem;
}

.form-submit {
  justify-self: start;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.account-message {
  margin: 1rem 0;
}
</style>
