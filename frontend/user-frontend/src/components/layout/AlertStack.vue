<script setup>
defineProps({
  error: { type: String, default: "" },
  notice: { type: String, default: "" },
});
const emit = defineEmits(["dismiss-error", "dismiss-notice"]);
</script>

<template>
  <div v-if="error || notice" class="toast-stack">
    <div v-if="error" class="toast error" role="alert">
      <span class="toast-tag">ERROR</span>
      <p>{{ error }}</p>
      <button aria-label="关闭错误提示" @click="emit('dismiss-error')">
        ✕
      </button>
    </div>
    <div v-if="notice" class="toast success" role="status">
      <span class="toast-tag">CLEAR!</span>
      <p>{{ notice }}</p>
      <button aria-label="关闭成功提示" @click="emit('dismiss-notice')">
        ✕
      </button>
    </div>
  </div>
</template>
