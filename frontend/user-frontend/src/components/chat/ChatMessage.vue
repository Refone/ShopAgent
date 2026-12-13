<script setup>
import { computed } from "vue";

import {
  actionHref,
  messageChoices,
  messageHtml,
  messageText,
} from "../../utils/messages";

const props = defineProps({
  message: { type: Object, required: true },
  choiceSending: { type: Boolean, default: false },
});
const emit = defineEmits(["select-choice", "navigate"]);

const isUser = computed(() => props.message.role === "USER");
const avatarLabel = computed(() =>
  props.message.role === "USER"
    ? "我"
    : props.message.role === "HUMAN"
      ? "人"
      : "AI",
);
const choices = computed(() => messageChoices(props.message));
const href = computed(() => actionHref(props.message));
</script>

<template>
  <article :class="['message', message.role.toLowerCase()]">
    <span class="avatar">{{ avatarLabel }}</span>
    <div class="bubble">
      <div v-if="isUser" class="message-text">{{ messageText(message) }}</div>
      <div
        v-else
        class="message-text markdown-body"
        v-html="messageHtml(message)"
      ></div>
      <small v-if="message.delivery_status === 'sending'" class="delivery-state"
        >发送中</small
      >
      <small
        v-else-if="message.delivery_status === 'failed'"
        class="delivery-state failed"
        >发送失败</small
      >
      <div
        v-if="choices.length"
        class="choice-list"
        aria-label="请选择咨询对象"
      >
        <button
          v-for="choice in choices"
          :key="`${choice.object_type}:${choice.object_id}`"
          :disabled="choiceSending"
          @click="emit('select-choice', choice)"
        >
          <span
            ><strong>{{ choice.label }}</strong
            ><small>{{ choice.description }}</small></span
          >
          <b>→</b>
        </button>
      </div>
      <button v-if="href" class="action-card" @click="emit('navigate', href)">
        <span
          ><strong>{{ message.content.page_action.label }}</strong
          ><small>{{ message.content.page_action.description }}</small></span
        ><b>→</b>
      </button>
    </div>
  </article>
</template>
