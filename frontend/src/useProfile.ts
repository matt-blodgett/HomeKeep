import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { ApiError, apiClient, TOKEN_STORAGE_KEY } from '@/api'

export const profilePath = '/api/auth/profile'

export async function readProfile(response: Response) {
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
  return { display_name: result.display_name, email: result.email }
}

export function useProfile() {
  const router = useRouter()
  const profile = ref<Awaited<ReturnType<typeof readProfile>>>()
  const loading = ref(true)
  const errorMessage = ref('')
  let active = true

  async function goToLogin() {
    if (active) await router.replace({ name: 'login' })
  }

  async function loadProfile() {
    loading.value = true
    errorMessage.value = ''
    try {
      profile.value = await readProfile(await apiClient.get(profilePath))
    } catch (error) {
      if (error instanceof ApiError && error.response.status === 401) {
        await goToLogin()
      } else {
        console.error('HomeKeep profile request failed:', error)
        errorMessage.value = 'Could not check your session. Please try again.'
      }
    } finally {
      loading.value = false
    }
  }

  function refreshRestoredPage(event: PageTransitionEvent) {
    if (event.persisted) window.location.reload()
  }

  function refreshChangedSession(event: StorageEvent) {
    if (event.storageArea === window.localStorage && (event.key === TOKEN_STORAGE_KEY || event.key === null)) {
      window.location.reload()
    }
  }

  onMounted(() => {
    window.addEventListener('pageshow', refreshRestoredPage)
    window.addEventListener('storage', refreshChangedSession)
    void loadProfile()
  })

  onUnmounted(() => {
    active = false
    window.removeEventListener('pageshow', refreshRestoredPage)
    window.removeEventListener('storage', refreshChangedSession)
  })

  return { profile, loading, errorMessage, loadProfile, goToLogin }
}
