<script setup lang="ts">
import { RouterView } from 'vue-router'
</script>

<template>
  <RouterView v-slot="{ Component, route: viewRoute }">
    <component :is="Component" :key="viewRoute.name" />
  </RouterView>
</template>

<style>
</style>
