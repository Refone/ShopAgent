<script setup>
import { useObservability } from "../../stores/observability";

const { metrics } = useObservability();
</script>

<template>
  <div class="metrics">
    <article>
      <span>AI Runs</span><strong>{{ metrics.ai.agent_runs || 0 }}</strong
      ><small>平均 {{ metrics.ai.average_latency_ms || 0 }} ms</small>
    </article>
    <article>
      <span>Token 用量</span
      ><strong>{{
        (metrics.ai.input_tokens || 0) + (metrics.ai.output_tokens || 0)
      }}</strong
      ><small
        >输入 {{ metrics.ai.input_tokens || 0 }} · 输出
        {{ metrics.ai.output_tokens || 0 }}</small
      >
    </article>
    <article>
      <span>会话</span><strong>{{ metrics.service.conversations || 0 }}</strong
      ><small>{{ metrics.service.queued || 0 }} 个排队</small>
    </article>
    <article>
      <span>人工介入</span><strong>{{ metrics.service.handoffs || 0 }}</strong
      ><small>{{ metrics.service.human || 0 }} 个进行中</small>
    </article>
    <article>
      <span>售后单</span><strong>{{ metrics.commerce.after_sales || 0 }}</strong
      ><small>{{ metrics.commerce.orders || 0 }} 笔订单</small>
    </article>
  </div>
</template>
