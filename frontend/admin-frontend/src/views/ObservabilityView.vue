<script setup>
import { useSession } from "../stores/session";
import MetricGrid from "./observability/MetricGrid.vue";
import RunInspector from "./observability/RunInspector.vue";
import RunList from "./observability/RunList.vue";

const { isAdmin } = useSession();
</script>

<template>
  <section class="observability-layout">
    <MetricGrid v-if="isAdmin" />
    <div class="audit-grid">
      <RunList />
      <RunInspector />
    </div>
  </section>
</template>
