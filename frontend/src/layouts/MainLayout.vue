<script setup lang="ts">
import { useQuasar } from 'quasar'
import { RouterView } from 'vue-router'
import { ref, computed, watch, onMounted } from 'vue'

const $q = useQuasar()

const darkMode = ref<boolean | 'auto'>(false)
const isLeftDrawerOpen = ref(false)

const darkModeOptions = [
  { label: 'Light Mode', value: false },
  { label: 'Dark Mode', value: true },
  { label: 'System', value: 'auto' }
]

const buildInfo = computed(() => {
  const version = import.meta.env.VITE_APP_VERSION
  const buildDate = import.meta.env.VITE_APP_BUILD_DATE
  const buildTime = import.meta.env.VITE_APP_BUILD_TIME

  const mode = import.meta.env.MODE
  // const baseUrl = import.meta.env.BASE_URL
  const isProd = import.meta.env.PROD
  const isDev = import.meta.env.DEV

  return {
    version: version,
    buildDate: buildDate,
    buildTime: buildTime,
    mode: mode,
    isProd: isProd,
    isDev: isDev
  }
})

function toggleLeftDrawer () {
  isLeftDrawerOpen.value = !isLeftDrawerOpen.value
}

watch(darkMode, (newValue, oldValue) => {
  if (newValue.valueOf() !== oldValue.valueOf()) {
    if (newValue === 'auto') {
      $q.dark.set('auto')
    } else {
      $q.dark.set(newValue.valueOf())
    }
  }
})

onMounted(() => {
  // TODO: save as user preference
  darkMode.value = $q.dark.isActive
})
</script>

<template>
  <q-layout view="hHh LpR fFf">

    <q-header bordered class="bg-primary text-white">
      <q-toolbar>
        <q-btn dense flat round icon="menu" aria-label="Toggle navigation" @click="toggleLeftDrawer" />
        <q-toolbar-title @click="$router.push({ name: 'home' })" style="cursor: pointer;">
          HomeKeep
        </q-toolbar-title>
        <q-space />

        <q-item v-if="!buildInfo.isDev">
          <q-item-section>
            <q-item-label>v{{ buildInfo.version }} - {{ buildInfo.mode }}</q-item-label>
            <q-item-label caption>Built: {{ buildInfo.buildDate }} {{ buildInfo.buildTime }}</q-item-label>
          </q-item-section>
        </q-item>
        <q-item v-if="!buildInfo.isProd">
          <q-item-section>
            <q-item-label>v{{ buildInfo.version }}</q-item-label>
          </q-item-section>
        </q-item>

      </q-toolbar>
    </q-header>

    <q-drawer show-if-above v-model="isLeftDrawerOpen" side="left" bordered>
      <q-list>
        <q-item :to="{ name: 'home' }" clickable v-ripple>
          <q-item-section>
            Home
          </q-item-section>
        </q-item>
        <q-item :to="{ name: 'account' }" clickable v-ripple>
          <q-item-section>
            Account
          </q-item-section>
        </q-item>
        <q-item :to="{ name: 'logout' }" clickable v-ripple>
          <q-item-section>
            Logout
          </q-item-section>
        </q-item>
        <q-item>
          <q-item-section>
            <q-select
              dense
              outlined
              emit-value map-options
              label="Color Theme"
              v-model="darkMode"
              :options="darkModeOptions"
            />
          </q-item-section>
        </q-item>
      </q-list>
    </q-drawer>

    <q-page-container>
      <RouterView v-slot="{ Component, route: viewRoute }">
        <component :is="Component" :key="viewRoute.name" />
      </RouterView>
    </q-page-container>

    <q-footer bordered class="bg-grey-8 text-white">
      <q-toolbar>
        <q-avatar>
          <q-icon name="home" />
        </q-avatar>
        <q-toolbar-title>
          HomeKeep
        </q-toolbar-title>
      </q-toolbar>
    </q-footer>

  </q-layout>
</template>
