<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: "" },
  large: { type: Boolean, default: false },
});
</script>

<template>
  <div :class="['empty', { large }]">
    <strong>{{ title }}</strong>
    <span v-if="description">{{ description }}</span>
  </div>
</template>
