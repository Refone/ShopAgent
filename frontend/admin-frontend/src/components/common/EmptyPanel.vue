<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: "" },
  large: { type: Boolean, default: false },
});
</script>

<template>
  <div :class="['empty', { large }]">
    <span class="empty-signal" aria-hidden="true">NO SIGNAL</span>
    <strong>{{ title }}</strong>
    <span v-if="description">{{ description }}</span>
  </div>
</template>
