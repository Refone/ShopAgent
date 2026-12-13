<script setup>
defineProps({
  error: { type: String, default: "" },
  notice: { type: String, default: "" },
});
const emit = defineEmits(["dismiss-error", "dismiss-notice"]);
</script>

<template>
  <div v-if="error" class="alert error" role="alert">
    {{ error }}
    <button aria-label="关闭错误提示" @click="emit('dismiss-error')">×</button>
  </div>
  <div v-if="notice" class="alert success" role="status">
    {{ notice }}
    <button aria-label="关闭成功提示" @click="emit('dismiss-notice')">×</button>
  </div>
</template>
