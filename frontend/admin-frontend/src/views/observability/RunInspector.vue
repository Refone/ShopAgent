<script setup>
import EmptyPanel from "../../components/common/EmptyPanel.vue";
import { useObservability } from "../../stores/observability";

const { selectedRun } = useObservability();
</script>

<template>
  <div class="px-panel inspector">
    <template v-if="selectedRun"
      ><header class="panel-head">
        <h2>INSPECT<span>Run 详情</span></h2>
        <span
          :class="['state', String(selectedRun.run.state || '').toLowerCase()]"
          >{{ selectedRun.run.state }}</span
        >
      </header>
      <dl class="data-card">
        <dt>Prompt</dt>
        <dd>{{ selectedRun.run.prompt_version }}</dd>
        <dt>Tokens</dt>
        <dd>
          输入 {{ selectedRun.run.input_tokens || 0 }} · 输出
          {{ selectedRun.run.output_tokens || 0 }}
        </dd>
        <dt>Outcome</dt>
        <dd>
          <pre>{{ JSON.stringify(selectedRun.run.outcome, null, 2) }}</pre>
        </dd>
      </dl>
      <h3 class="sub-head">TOOL CALLS · 工具调用</h3>
      <article
        v-for="call in selectedRun.tool_calls"
        :key="call.tool_call_id"
        class="tool-call"
      >
        <header>
          <strong>{{ call.tool_name }}</strong
          ><small>{{ call.latency_ms }} ms</small>
        </header>
        <pre>{{ JSON.stringify(call.arguments, null, 2) }}</pre>
      </article></template
    >
    <EmptyPanel
      v-else
      large
      title="选择一次 Run"
      description="查看最终结果与只读工具调用审计"
    />
  </div>
</template>
