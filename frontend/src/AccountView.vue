<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'

const props = defineProps<{ page: 'login' | 'signup' | 'app' }>()
const tokenStorageKey = 'homekeep.access_token'

type AuthEndpoint = 'profile' | 'login' | 'signup' | 'logout'

interface Profile {
  display_name: string
  email: string
}

class AuthError extends Error {
  constructor(readonly status: number) {
    super(`Account request returned HTTP ${status}`)
  }
}

const profile = ref<Profile>()
const displayName = ref('')
const email = ref('')
const password = ref('')
const checkingProfile = ref(true)
const busy = ref(false)
const errorMessage = ref('')
const notice = ref('')

async function authRequest(path: AuthEndpoint, method = 'GET', body?: object): Promise<Response> {
  const token = window.localStorage.getItem(tokenStorageKey)
  const headers = new Headers()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (body !== undefined) headers.set('Content-Type', 'application/json')
  const response = await fetch(`/api/auth/${path}`, {
    method,
    headers,
    body: JSON.stringify(body),
  })
  const sessionEnded = (path === 'profile' && response.status === 401)
    || (path === 'logout' && (response.ok || response.status === 401))
  if (token && sessionEnded && window.localStorage.getItem(tokenStorageKey) === token) {
    window.localStorage.removeItem(tokenStorageKey)
  }
  if (!response.ok) throw new AuthError(response.status)
  return response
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
  window.localStorage.setItem(tokenStorageKey, result.access_token)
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
  return error instanceof AuthError && error.status === status
}

function showRequestError(error: unknown, message: string) {
  console.error('HomeKeep account request failed:', error)
  errorMessage.value = message
}

async function loadProfile() {
  checkingProfile.value = true
  errorMessage.value = ''
  try {
    const response = await authRequest('profile')
    if (props.page === 'app') {
      await setProfile(response)
    } else {
      window.location.replace('/app')
    }
  } catch (error) {
    if (isAuthError(error, 401)) {
      if (props.page === 'app') window.location.replace('/login')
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
    window.location.replace('/app')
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

async function saveProfile() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    await setProfile(await authRequest('profile', 'PATCH', { display_name: displayName.value }))
    notice.value = 'Profile saved.'
  } catch (error) {
    if (isAuthError(error, 401)) {
      window.location.replace('/login')
    } else if (isAuthError(error, 422)) {
      errorMessage.value = 'Enter a display name between 1 and 80 characters.'
    } else {
      showRequestError(error, 'Could not save your profile. Please try again.')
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
    await authRequest('logout', 'POST')
    window.location.replace('/login')
  } catch (error) {
    if (isAuthError(error, 401)) {
      window.location.replace('/login')
    } else {
      showRequestError(error, 'Could not sign out. Please try again.')
      busy.value = false
    }
  }
}
</script>

<template>
  <section v-if="page === 'app'" aria-labelledby="account-title">
    <h2 id="account-title">Home dashboard</h2>
    <p v-if="checkingProfile" role="status">Checking your session...</p>
    <template v-else-if="profile">
      <p>Welcome, {{ profile.display_name }}. Your HomeKeep workspace will appear here.</p>
      <h3>Your profile</h3>
      <p><strong>Email:</strong> {{ profile.email }}</p>
      <form @submit.prevent="saveProfile">
        <label for="profile-name">Display name</label>
        <input id="profile-name" v-model.trim="displayName" autocomplete="nickname" required maxlength="80" />
        <div class="actions">
          <button :disabled="busy" type="submit">Save profile</button>
          <button :disabled="busy" class="secondary" type="button" @click="signOut">Sign out</button>
        </div>
      </form>
      <p v-if="notice" role="status">{{ notice }}</p>
    </template>
    <p v-if="errorMessage" class="error" role="alert">{{ errorMessage }}</p>
    <button v-if="!checkingProfile && !profile && errorMessage" type="button" @click="loadProfile">
      Try again
    </button>
  </section>

  <section v-else aria-labelledby="account-title">
    <h2 id="account-title">{{ page === 'signup' ? 'Create an account' : 'Sign in' }}</h2>
    <p v-if="checkingProfile" role="status">Checking your session...</p>
    <form v-else @submit.prevent="submitCredentials">
      <label v-if="page === 'signup'" for="display-name">Display name</label>
      <input v-if="page === 'signup'" id="display-name" v-model.trim="displayName"
        autocomplete="nickname" required maxlength="80" />
      <label for="email">Email</label>
      <input id="email" v-model.trim="email" type="email" autocomplete="username" required />
      <label for="password">Password</label>
      <small v-if="page === 'signup'" id="password-hint">Use at least 12 characters.</small>
      <input id="password" v-model="password" type="password" required maxlength="128"
        :aria-describedby="page === 'signup' ? 'password-hint' : undefined"
        :autocomplete="page === 'signup' ? 'new-password' : 'current-password'"
        :minlength="page === 'signup' ? 12 : undefined" />
      <button :disabled="busy" type="submit">{{ page === 'signup' ? 'Create account' : 'Sign in' }}</button>
    </form>
    <p v-if="errorMessage" class="error" role="alert">{{ errorMessage }}</p>
    <p v-if="page === 'signup'">Already have an account? <a href="/login">Sign in</a></p>
    <p v-else>New to HomeKeep? <a href="/signup">Create an account</a></p>
  </section>
</template>

<style scoped>
form {
  display: grid;
  gap: 0.5rem;
}

label {
  font-weight: 600;
}

input,
button {
  box-sizing: border-box;
  padding: 0.5rem 0.75rem;
  border: 1px solid #718477;
  border-radius: 0.375rem;
  font: inherit;
}

input {
  width: 100%;
  margin-bottom: 0.5rem;
}

button {
  justify-self: start;
  color: white;
  background: #28553b;
  cursor: pointer;
}

button.secondary {
  color: #28553b;
  background: white;
}

button:disabled {
  opacity: 0.65;
  cursor: wait;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.error {
  color: #9c2828;
}
</style>
