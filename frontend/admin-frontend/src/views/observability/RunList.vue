<script setup>
import { useObservability } from "../../stores/observability";

const { runs, inspectRun } = useObservability();
</script>

<template>
  <div class="panel runs">
    <div class="panel-title">
      <h2>最近运行</h2>
      <span>{{ runs.length }}</span>
    </div>
    <button
      v-for="run in runs"
      :key="run.id"
      class="run-row"
      @click="inspectRun(run)"
    >
      <span
        ><strong>{{ run.id }}</strong
        ><small>{{ run.conversation_id }} · {{ run.model_name }}</small></span
      ><span :class="['state', String(run.state || '').toLowerCase()]">{{
        run.state
      }}</span
      ><b>{{ run.latency_ms || 0 }} ms</b>
    </button>
  </div>
</template>
