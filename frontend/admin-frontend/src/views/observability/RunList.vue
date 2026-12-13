<script setup>
import EmptyPanel from "../../components/common/EmptyPanel.vue";
import { useObservability } from "../../stores/observability";

const { runs, selectedRun, inspectRun } = useObservability();
</script>

<template>
  <div class="px-panel run-log">
    <header class="panel-head">
      <h2>RUN LOG<span>最近运行</span></h2>
      <b class="counter">{{ String(runs.length).padStart(2, "0") }}</b>
    </header>
    <div class="run-scroll">
      <button
        v-for="run in runs"
        :key="run.id"
        :class="['run-row', { selected: selectedRun?.run?.id === run.id }]"
        @click="inspectRun(run)"
      >
        <span
          :class="['run-led', String(run.state || '').toLowerCase()]"
          aria-hidden="true"
        ></span>
        <span class="run-text"
          ><strong>{{ run.id }}</strong
          ><small>{{ run.conversation_id }} · {{ run.model_name }}</small></span
        ><span :class="['state', String(run.state || '').toLowerCase()]">{{
          run.state
        }}</span
        ><b>{{ run.latency_ms || 0 }} ms</b>
      </button>
      <EmptyPanel
        v-if="!runs.length"
        title="暂无运行记录"
        description="AI 处理会话后会在此出现"
      />
    </div>
  </div>
</template>
