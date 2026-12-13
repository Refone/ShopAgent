<script setup>
defineProps({
  state: { type: String, default: "idle" },
  message: { type: String, default: "" },
});
</script>

<template>
  <article
    v-if="message"
    :class="['message', 'ai-processing', state]"
    role="status"
    aria-live="polite"
  >
    <span class="avatar">AI</span>
    <div class="bubble processing-bubble">
      <span
        v-if="state === 'active'"
        class="processing-dots"
        aria-hidden="true"
      >
        <i></i><i></i><i></i>
      </span>
      <span v-else class="processing-failed-mark" aria-hidden="true">!</span>
      <span>{{ message }}</span>
    </div>
  </article>
</template>
