<script setup>
import { computed } from "vue";

import { useObservability } from "../../stores/observability";

const { metrics } = useObservability();

const cards = computed(() => [
  {
    key: "runs",
    tone: "cyan",
    label: "AI Runs",
    value: metrics.ai.agent_runs || 0,
    sub: `平均 ${Math.round(metrics.ai.average_latency_ms || 0)} ms`,
  },
  {
    key: "tokens",
    tone: "magenta",
    label: "Token 用量",
    value: (metrics.ai.input_tokens || 0) + (metrics.ai.output_tokens || 0),
    sub: `输入 ${metrics.ai.input_tokens || 0} · 输出 ${metrics.ai.output_tokens || 0}`,
  },
  {
    key: "conversations",
    tone: "green",
    label: "会话",
    value: metrics.service.conversations || 0,
    sub: `${metrics.service.queued || 0} 个排队`,
  },
  {
    key: "handoffs",
    tone: "yellow",
    label: "人工介入",
    value: metrics.service.handoffs || 0,
    sub: `${metrics.service.human || 0} 个进行中`,
  },
  {
    key: "after-sales",
    tone: "violet",
    label: "售后单",
    value: metrics.commerce.after_sales || 0,
    sub: `${metrics.commerce.orders || 0} 笔订单`,
  },
]);
</script>

<template>
  <div class="scoreboard">
    <article
      v-for="(card, index) in cards"
      :key="card.key"
      :class="['score', `tone-${card.tone}`]"
    >
      <span class="score-rank">{{ index + 1 }}UP</span>
      <span class="score-label">{{ card.label }}</span>
      <strong class="score-value">{{ card.value }}</strong>
      <small>{{ card.sub }}</small>
    </article>
  </div>
</template>
