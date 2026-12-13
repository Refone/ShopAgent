<script setup>
import ChatComposer from "../components/chat/ChatComposer.vue";
import ChatIntro from "../components/chat/ChatIntro.vue";
import ChatMessage from "../components/chat/ChatMessage.vue";
import EmptyChat from "../components/chat/EmptyChat.vue";
import ProcessingMessage from "../components/chat/ProcessingMessage.vue";
import { useRoute } from "../composables/useRoute";
import { useChat } from "../stores/chat";

const { navigate } = useRoute();
const {
  messages,
  messageList,
  draft,
  chatState,
  conversationMode,
  serviceLabel,
  aiProcessingState,
  aiProcessingMessage,
  choiceSending,
  selectChoice,
  sendMessage,
} = useChat();

function pickSuggestion(text) {
  draft.value = text;
  sendMessage();
}
</script>

<template>
  <section class="chat-layout">
    <div class="chat-workspace">
      <ChatIntro
        :conversation-mode="conversationMode"
        :service-label="serviceLabel"
        :chat-state="chatState"
      />
      <section
        ref="messageList"
        class="messages"
        aria-label="对话消息"
        aria-live="polite"
      >
        <EmptyChat v-if="!messages.length" @pick="pickSuggestion" />
        <ChatMessage
          v-for="(message, index) in messages"
          :key="index"
          :message="message"
          :choice-sending="choiceSending"
          @select-choice="selectChoice"
          @navigate="navigate"
        />
        <ProcessingMessage
          :state="aiProcessingState"
          :message="aiProcessingMessage"
        />
      </section>
      <ChatComposer v-model="draft" @submit="sendMessage" />
    </div>
  </section>
</template>
