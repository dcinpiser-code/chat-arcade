<script setup lang="ts">
import { toastMessage } from './api'
</script>

<template>
  <router-view />
  <div v-if="toastMessage" class="toast-bar">{{ toastMessage }}</div>
</template>
