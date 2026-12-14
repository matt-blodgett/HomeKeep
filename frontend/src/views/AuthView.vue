<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { ApiError, apiClient } from '@/api'
import { profilePath } from '@/useProfile'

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


async function handleFormSubmit (result: Promise<null | string>) {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''

  try {
    const res = await result
    errorMessage.value = res || ''
    if (active) await router.replace({ name: 'home' })
  } catch (error) {
    if (error instanceof ApiError) {
      errorMessage.value = error.errorMessage || 'An unknown error occurred.'
    } else {
      errorMessage.value = 'Could not connect to your account. Please try again.'
    }
  } finally {
    busy.value = false
  }
}

async function signUp() {
  console.log('signUp', busy.value, errorMessage.value, email.value, displayName.value, password.value, active)
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''

  const postData = {
    email: email.value,
    password: password.value,
    display_name: displayName.value,
  }

  try {
    const response = await apiClient.post('/api/auth/signup', postData)
    if (response.ok) {
      // Signup successful - log in
      if (active) await router.replace({ name: 'home' })
    } else {
      errorMessage.value = 'Signup failed'
    }
  } catch (error) {
    if (error instanceof ApiError) {
      errorMessage.value = error.errorMessage || 'An unknown error occurred.'
    } else {
      errorMessage.value = 'Could not connect to your account. Please try again.'
    }
  } finally {
    busy.value = false
  }
}

async function signIn() {
  const credentials = {
    email: email.value,
    password: password.value
  }
  await handleFormSubmit(apiClient.login(credentials))
}

async function signOut() {
  if (busy.value) return
  busy.value = true
  errorMessage.value = ''

  try {
    await apiClient.post('/api/auth/logout')
    // TODO: TESTING
    await new Promise(resolve => setTimeout(resolve, 1000)) // Optional: small delay to ensure logout is processed before redirecting
  } catch (error) {
    if (error instanceof ApiError && error.response.status === 401) {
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
    if (apiClient.isAuthenticated()) {
      await apiClient.get(profilePath)
      if (active) {
        await router.replace({ name: 'home' })
      }
    }
  } catch (error) {
    if (!(error instanceof ApiError && error.response.status === 401)) {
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
</script>

<template>
  <q-page>

    <q-card flat>

    <q-card-section v-if="page === 'logout'">
      <p>Logging out...</p>
    </q-card-section>

    <q-card-section v-else>
      <div class="text-h5">{{ page === 'signup' ? 'Sign Up' : 'Sign In' }}</div>

      <q-banner v-if="checkingSession" rounded role="status">
        <template #avatar>
          <q-spinner color="primary" aria-hidden="true" />
        </template>
          Checking your session...
      </q-banner>

      <q-form v-else class="auth-form">
        <div class="row q-mt-md" v-if="page === 'signup'">
          <div class="col">
            <q-input for="display-name" v-model.trim="displayName" label="Display name"
              outlined stack-label autocomplete="nickname" required maxlength="80" :disable="busy" />
          </div>
        </div>
        <div class="row q-mt-md">
          <div class="col">
            <q-input for="email" v-model.trim="email" label="Email" outlined stack-label
              type="email" autocomplete="username" required :disable="busy" />
          </div>
        </div>
        <div class="row q-mt-md">
          <div class="col">
            <q-input
              for="password"
              required
              type="password"
              outlined stack-label
              label="Password"
              v-model="password"
              maxlength="128"
              :disable="busy"
              :bottom-slots="page === 'signup'"
              :rules="page === 'signup' ? signupPasswordRules : undefined" lazy-rules="ondemand"
              :aria-describedby="page === 'signup' ? 'password-hint' : undefined"
              :autocomplete="page === 'signup' ? 'new-password' : 'current-password'"
              :minlength="page === 'signup' ? 12 : undefined"
              @keyup.enter="page === 'signup' ? signUp() : signIn()"
            >
              <template v-if="page === 'signup'" #hint>
                <span id="password-hint">Use at least 12 characters.</span>
              </template>
            </q-input>
          </div>
        </div>
      </q-form>

      <q-banner v-if="errorMessage" class="q-my-md bg-red-1 text-negative" rounded role="alert">
        {{ errorMessage }}
      </q-banner>

      </q-card-section>

      <q-card-actions class="q-ml-sm" v-if="['signup', 'login'].includes(page)">
        <q-btn v-if="page === 'signup'" label="Create Account" :disable="busy" color="primary" no-caps @click="signUp()" />
        <q-btn v-if="page === 'login'" label="Sign In" :disable="busy" color="primary" no-caps @click="signIn()" />
      </q-card-actions>

      <q-card-section>
        <p v-if="page === 'signup'" class="q-mt-md">
          Already have an account? <router-link :to="{ name: 'login' }" class="text-primary q-ml-xs">Sign in</router-link>
        </p>
        <p v-else class="q-mt-md">
          New to HomeKeep? <router-link :to="{ name: 'signup' }" class="text-primary q-ml-xs">Create an account</router-link>
        </p>
      </q-card-section>
    </q-card>

  </q-page>
</template>

<style scoped>
</style>
