<script setup lang="ts">
</script>

<template>
  <q-layout view="hHh LpR fFf">

    <q-header bordered class="bg-primary text-white">
      <q-toolbar>
        <q-toolbar-title @click="$router.push({ name: 'landing' })" style="cursor: pointer;">
          HomeKeep
        </q-toolbar-title>
      </q-toolbar>
    </q-header>

    <q-page-container>
      <router-view />
    </q-page-container>

    <q-footer bordered class="landing-layout-footer">
      <q-toolbar class="q-pa-none">
        <q-avatar>
          <q-icon name="copyright" size="22px" />
        </q-avatar>
        <q-toolbar-title class="q-pa-none">
          Copyright 2026
        </q-toolbar-title>
      </q-toolbar>
    </q-footer>

  </q-layout>
</template>

<style scoped lang="sass">
.landing-layout-footer
  background-color: $grey-8
  color: #FFFFFF
  .q-toolbar__title
    font-size: 16px
</style>
