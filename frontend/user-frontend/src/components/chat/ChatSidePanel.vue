<script setup>
import { computed } from "vue";

import { AVATARS } from "../../utils/pixelArt";
import PixelArt from "../common/PixelArt.vue";

const props = defineProps({
  conversationMode: { type: String, default: "BOT" },
  serviceLabel: { type: String, default: "" },
  chatState: { type: String, default: "closed" },
  messageCount: { type: Number, default: 0 },
});

const isHuman = computed(() =>
  ["HUMAN", "QUEUED"].includes(props.conversationMode),
);
const modeSteps = computed(() => [
  { key: "AI", label: "AI 客服", lit: ["AI", "BOT"] },
  { key: "QUEUED", label: "等待人工", lit: ["QUEUED"] },
  { key: "HUMAN", label: "人工服务", lit: ["HUMAN"] },
]);
</script>

<template>
  <aside class="comm-side" aria-label="客服状态">
    <section class="px-frame comm-operator">
      <div class="operator-portrait">
        <PixelArt
          :map="isHuman ? AVATARS.human : AVATARS.ai"
          mirror
          :label="isHuman ? '人工客服头像' : 'AI 客服头像'"
        />
      </div>
      <div>
        <p class="comm-label">OPERATOR</p>
        <strong :class="['service-mode', conversationMode.toLowerCase()]">{{
          serviceLabel
        }}</strong>
        <span :class="['link-led', chatState]">
          {{ chatState === "connected" ? "● 在线" : "○ 连接中" }}
        </span>
      </div>
    </section>

    <section class="px-frame comm-modes">
      <p class="comm-label">SERVICE MODE</p>
      <ol>
        <li
          v-for="step in modeSteps"
          :key="step.key"
          :class="{ lit: step.lit.includes(conversationMode) }"
        >
          <i aria-hidden="true"></i>{{ step.label }}
        </li>
      </ol>
    </section>

    <section class="px-frame comm-help">
      <p class="comm-label">HOW TO PLAY</p>
      <ul>
        <li><kbd>ENTER</kbd> 发送消息</li>
        <li><kbd>SHIFT</kbd>+<kbd>ENTER</kbd> 换行</li>
        <li><kbd>▶</kbd> 选择客服给出的选项</li>
        <li><kbd>WARP</kbd> 跳转到业务页面办理</li>
      </ul>
      <p class="comm-count">
        LOG <b>{{ String(messageCount).padStart(3, "0") }}</b>
      </p>
    </section>
  </aside>
</template>
