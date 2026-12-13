<script setup>
import EmptyPanel from "../../components/common/EmptyPanel.vue";
import { useHandoffs } from "../../stores/handoffs";

const { handoffs, selectedHandoff, openHandoff } = useHandoffs();
</script>

<template>
  <div class="queue panel">
    <div class="panel-title">
      <h2>待处理会话</h2>
      <span>{{ handoffs.length }}</span>
    </div>
    <div class="queue-scroll">
      <button
        v-for="item in handoffs"
        :key="item.id"
        :class="['queue-item', { active: selectedHandoff?.id === item.id }]"
        @click="openHandoff(item)"
      >
        <span class="customer-avatar">{{ item.user_id.slice(-2) }}</span
        ><span
          ><strong>{{ item.user_id }}</strong
          ><small>{{ item.summary }}</small></span
        ><b>{{
          item.status === "ACTIVE" ? `处理中 · ${item.staff_id}` : "等待"
        }}</b>
      </button>
      <EmptyPanel
        v-if="!handoffs.length"
        title="队列已清空"
        description="当前没有需要人工介入的会话"
      />
    </div>
  </div>
</template>
