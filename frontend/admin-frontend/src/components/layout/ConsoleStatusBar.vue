<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";

const props = defineProps({
  section: { type: String, required: true },
  name: { type: String, default: "" },
});

const now = ref(new Date());
let timer;
onMounted(() => {
  timer = window.setInterval(() => {
    now.value = new Date();
  }, 1000);
});
onBeforeUnmount(() => window.clearInterval(timer));

const title = computed(
  () =>
    ({
      handoffs: { code: "HANDOFF.SYS", label: "人工工作台" },
      observability: { code: "MONITOR.SYS", label: "监控指标" },
      knowledge: { code: "DATABANK.SYS", label: "知识库" },
    })[props.section] || { code: "SYS", label: "" },
);
const clock = computed(() => now.value.toLocaleTimeString("zh-CN"));
</script>

<template>
  <header class="status-bar">
    <div class="status-title">
      <span class="status-path">C:\JOJA\</span>
      <strong>{{ title.code }}</strong>
      <small>{{ title.label }}</small>
    </div>
    <div class="status-meta">
      <span class="status-led">ONLINE</span>
      <span v-if="name" class="status-user">OP: {{ name }}</span>
      <time class="status-clock">{{ clock }}</time>
    </div>
  </header>
</template>
