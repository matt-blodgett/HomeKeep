<script setup lang="ts">
import { RouterView } from 'vue-router'
import { ref } from 'vue'

const leftDrawerOpen = ref(false)
function toggleLeftDrawer () {
  leftDrawerOpen.value = !leftDrawerOpen.value
}
</script>

<template>
  <q-layout view="hHh LpR fFf">

    <q-header bordered class="bg-primary text-white">
      <q-toolbar>
        <q-btn dense flat round icon="menu" aria-label="Toggle navigation" @click="toggleLeftDrawer" />

        <q-toolbar-title>
          <q-avatar>
            <q-icon name="home" />
          </q-avatar>
            Main Layout
        </q-toolbar-title>
      </q-toolbar>
    </q-header>

    <q-drawer show-if-above v-model="leftDrawerOpen" side="left" bordered>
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
      </q-list>
    </q-drawer>

    <q-page-container>
      <RouterView v-slot="{ Component, route: viewRoute }">
        <component :is="Component" :key="viewRoute.name" />
      </RouterView>
    </q-page-container>

    <q-footer bordered class="bg-grey-8 text-white">
      <q-toolbar>
        <q-toolbar-title>
          <q-avatar>
            <q-icon name="warning" />
          </q-avatar>
          <div>Main Layout</div>
        </q-toolbar-title>
      </q-toolbar>
    </q-footer>

  </q-layout>
</template>
