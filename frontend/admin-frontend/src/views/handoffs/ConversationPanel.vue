<script setup>
import { computed } from "vue";

import EmptyPanel from "../../components/common/EmptyPanel.vue";
import PixelArt from "../../components/common/PixelArt.vue";
import { useHandoffs } from "../../stores/handoffs";
import { isSystemNotice, messageText } from "../../utils/messages";
import { identicon } from "../../utils/pixelArt";

const {
  selectedHandoff,
  conversation,
  transcriptRef,
  reply,
  accepting,
  canManageSelectedHandoff,
  acceptHandoff,
  sendReply,
  resolveHandoff,
} = useHandoffs();

const placeholder = computed(() => {
  if (canManageSelectedHandoff.value) return "回复用户";
  if (selectedHandoff.value?.status === "WAITING") return "接入后回复用户";
  return `由 ${selectedHandoff.value?.staff_id} 处理中`;
});
const roleTag = (role) =>
  ({ USER: "USER", HUMAN: "STAFF", AI: "AI", SYSTEM: "SYS" })[role] || role;
</script>

<template>
  <div class="px-panel channel">
    <template v-if="selectedHandoff && conversation">
      <header class="channel-head">
        <span class="signal-avatar large"
          ><PixelArt :map="identicon(selectedHandoff.user_id)" mirror
        /></span>
        <div class="channel-title">
          <strong>{{ selectedHandoff.user_id }}</strong
          ><small>{{ selectedHandoff.summary }}</small>
        </div>
        <div class="channel-actions">
          <button
            v-if="selectedHandoff.status === 'WAITING'"
            class="px-btn px-btn-go"
            :disabled="accepting"
            @click="acceptHandoff"
          >
            {{ accepting ? "接入中…" : "▶ 接入会话" }}
          </button>
          <button
            v-else-if="canManageSelectedHandoff"
            class="px-btn px-btn-danger"
            @click="resolveHandoff"
          >
            ■ 结束服务
          </button>
          <small v-else class="locked"
            >🔒 由 {{ selectedHandoff.staff_id }} 处理中</small
          >
        </div>
      </header>
      <div
        ref="transcriptRef"
        class="channel-log"
        aria-label="会话记录"
        aria-live="polite"
      >
        <template
          v-for="(message, index) in conversation.messages"
          :key="index"
        >
          <div v-if="isSystemNotice(message)" class="sys-line">
            <span>{{ messageText(message) }}</span>
          </div>
          <article v-else :class="['log-line', message.role.toLowerCase()]">
            <small class="log-role">{{ roleTag(message.role) }}</small>
            <p>{{ messageText(message) }}</p>
          </article>
        </template>
      </div>
      <form class="channel-input" @submit.prevent="sendReply">
        <span aria-hidden="true">&gt;_</span>
        <textarea
          v-model="reply"
          rows="2"
          aria-label="回复用户"
          :disabled="!canManageSelectedHandoff"
          :placeholder="placeholder"
        /><button
          class="px-btn px-btn-go"
          :disabled="!canManageSelectedHandoff || !reply.trim()"
        >
          发送
        </button>
      </form>
    </template>
    <EmptyPanel
      v-else
      large
      title="选择一条会话"
      description="查看上下文并接入人工服务"
    />
  </div>
</template>
