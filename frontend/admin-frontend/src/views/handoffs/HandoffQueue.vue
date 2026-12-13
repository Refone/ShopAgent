<script setup>
import EmptyPanel from "../../components/common/EmptyPanel.vue";
import PixelArt from "../../components/common/PixelArt.vue";
import { useHandoffs } from "../../stores/handoffs";
import { identicon } from "../../utils/pixelArt";

const { handoffs, selectedHandoff, openHandoff } = useHandoffs();
</script>

<template>
  <div class="px-panel signal-queue">
    <header class="panel-head">
      <h2>INCOMING<span>待处理会话</span></h2>
      <b class="counter">{{ String(handoffs.length).padStart(2, "0") }}</b>
    </header>
    <div class="signal-scroll">
      <button
        v-for="item in handoffs"
        :key="item.id"
        :class="[
          'signal',
          item.status === 'ACTIVE' ? 'is-active' : 'is-waiting',
          { selected: selectedHandoff?.id === item.id },
        ]"
        @click="openHandoff(item)"
      >
        <span class="signal-avatar"
          ><PixelArt :map="identicon(item.user_id)" mirror
        /></span>
        <span class="signal-text"
          ><strong>{{ item.user_id }}</strong
          ><small>{{ item.summary }}</small></span
        >
        <b class="signal-state">{{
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
