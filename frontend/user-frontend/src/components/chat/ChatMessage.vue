<script setup>
import { computed } from "vue";

import {
  actionHref,
  messageChoices,
  messageHtml,
  messageText,
} from "../../utils/messages";
import { AVATARS } from "../../utils/pixelArt";
import PixelArt from "../common/PixelArt.vue";

const props = defineProps({
  message: { type: Object, required: true },
  choiceSending: { type: Boolean, default: false },
});
const emit = defineEmits(["select-choice", "navigate"]);

const isUser = computed(() => props.message.role === "USER");
const isSystem = computed(() => props.message.role === "SYSTEM");
const speaker = computed(
  () =>
    ({
      USER: { name: "1P · 我", avatar: AVATARS.player },
      HUMAN: { name: "OPERATOR · 人工客服", avatar: AVATARS.human },
    })[props.message.role] || { name: "AI-UNIT · AI 客服", avatar: AVATARS.ai },
);
const choices = computed(() => messageChoices(props.message));
const href = computed(() => actionHref(props.message));
</script>

<template>
  <div v-if="isSystem" class="system-line" role="status">
    <span>{{ messageText(message) }}</span>
  </div>
  <article v-else :class="['dialog-message', message.role.toLowerCase()]">
    <div class="dialog-portrait">
      <PixelArt :map="speaker.avatar" mirror />
    </div>
    <div class="dialog-body">
      <span class="dialog-name">{{ speaker.name }}</span>
      <div class="dialog-bubble">
        <div v-if="isUser" class="message-text">{{ messageText(message) }}</div>
        <div
          v-else
          class="message-text markdown-body"
          v-html="messageHtml(message)"
        ></div>
        <small
          v-if="message.delivery_status === 'sending'"
          class="delivery-state"
          >SENDING…</small
        >
        <small
          v-else-if="message.delivery_status === 'failed'"
          class="delivery-state failed"
          >✕ 发送失败</small
        >
      </div>
      <div
        v-if="choices.length"
        class="choice-menu"
        aria-label="请选择咨询对象"
      >
        <button
          v-for="choice in choices"
          :key="`${choice.object_type}:${choice.object_id}`"
          :disabled="choiceSending"
          @click="emit('select-choice', choice)"
        >
          <span class="choice-cursor" aria-hidden="true">▶</span>
          <span class="choice-text"
            ><strong>{{ choice.label }}</strong
            ><small>{{ choice.description }}</small></span
          >
        </button>
      </div>
      <button v-if="href" class="warp-gate" @click="emit('navigate', href)">
        <span class="warp-tag">WARP</span>
        <span class="warp-text"
          ><strong>{{ message.content.page_action.label }}</strong
          ><small>{{ message.content.page_action.description }}</small></span
        >
        <b aria-hidden="true">»</b>
      </button>
    </div>
  </article>
</template>
