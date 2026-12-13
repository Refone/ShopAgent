<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: "" },
});
</script>

<template>
  <div class="empty-state px-frame">
    <span class="empty-glitch" aria-hidden="true">NO DATA</span>
    <h2>{{ title }}</h2>
    <p v-if="subtitle">{{ subtitle }}</p>
    <span class="blink" aria-hidden="true">_</span>
  </div>
</template>
