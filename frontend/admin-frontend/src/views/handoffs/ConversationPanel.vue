<script setup>
import { computed } from "vue";

import EmptyPanel from "../../components/common/EmptyPanel.vue";
import { useHandoffs } from "../../stores/handoffs";
import { isSystemNotice, messageText } from "../../utils/messages";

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
</script>

<template>
  <div class="conversation panel">
    <template v-if="selectedHandoff && conversation">
      <div class="conversation-head">
        <div>
          <strong>{{ selectedHandoff.user_id }}</strong
          ><small>{{ selectedHandoff.summary }}</small>
        </div>
        <div>
          <button
            v-if="selectedHandoff.status === 'WAITING'"
            :disabled="accepting"
            @click="acceptHandoff"
          >
            {{ accepting ? "接入中…" : "接入会话" }}
          </button>
          <button
            v-else-if="canManageSelectedHandoff"
            class="ghost"
            @click="resolveHandoff"
          >
            结束服务
          </button>
          <template v-else>
            <small>由 {{ selectedHandoff.staff_id }} 处理中</small>
          </template>
        </div>
      </div>
      <div
        ref="transcriptRef"
        class="transcript"
        aria-label="会话记录"
        aria-live="polite"
      >
        <template
          v-for="(message, index) in conversation.messages"
          :key="index"
        >
          <div v-if="isSystemNotice(message)" class="system-notice">
            <span>{{ messageText(message) }}</span>
          </div>
          <article v-else :class="message.role.toLowerCase()">
            <small>{{ message.role }}</small>
            <p>{{ messageText(message) }}</p>
          </article>
        </template>
      </div>
      <form class="reply-box" @submit.prevent="sendReply">
        <textarea
          v-model="reply"
          rows="2"
          aria-label="回复用户"
          :disabled="!canManageSelectedHandoff"
          :placeholder="placeholder"
        /><button :disabled="!canManageSelectedHandoff || !reply.trim()">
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
