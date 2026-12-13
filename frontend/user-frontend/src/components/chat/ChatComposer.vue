<script setup>
const model = defineModel({ type: String, default: "" });
const emit = defineEmits(["submit"]);

function submit() {
  if (!model.value.trim()) return;
  emit("submit");
}
</script>

<template>
  <form class="composer" @submit.prevent="submit">
    <textarea
      v-model="model"
      rows="2"
      aria-label="输入客服问题"
      placeholder="描述你的问题；业务操作会在对应页面确认"
      @keydown.enter.exact.prevent="submit"
    />
    <button :disabled="!model.trim()">发送</button>
  </form>
</template>
