<script setup>
import EmptyState from "../components/common/EmptyState.vue";
import { useChat } from "../stores/chat";
import { messageText } from "../utils/messages";

const {
  historyGroups,
  expandedConversationIds,
  conversationUuid,
  toggleHistoryGroup,
} = useChat();
</script>

<template>
  <section class="history-hero">
    <div>
      <p class="eyebrow">CONVERSATION ARCHIVE</p>
      <h1>历史会话</h1>
      <p>按照会话开始时间整理，展开即可回看当时的完整咨询记录。</p>
    </div>
    <span>{{ historyGroups.length }} 次会话</span>
  </section>

  <section class="history-list" aria-label="历史会话列表">
    <article
      v-for="(group, index) in historyGroups"
      :key="group.id"
      :class="[
        'history-group',
        { expanded: expandedConversationIds.has(group.id) },
      ]"
    >
      <button
        class="history-group-head"
        :aria-expanded="expandedConversationIds.has(group.id)"
        @click="toggleHistoryGroup(group.id)"
      >
        <span class="history-index">{{
          String(index + 1).padStart(2, "0")
        }}</span>
        <span class="history-summary">
          <span>
            <strong>{{ group.title }}</strong>
            <b v-if="group.id === conversationUuid">当前会话</b>
          </span>
          <small>{{ group.preview }}</small>
        </span>
        <span class="history-count"
          >{{ group.messages.length }} 条 <b>⌄</b></span
        >
      </button>

      <div
        v-if="expandedConversationIds.has(group.id)"
        class="history-transcript"
      >
        <article
          v-for="(message, msgIndex) in group.messages"
          :key="msgIndex"
          :class="['history-message', message.role.toLowerCase()]"
        >
          <span>{{
            message.role === "USER"
              ? "我"
              : message.role === "HUMAN"
                ? "人工客服"
                : "AI 客服"
          }}</span>
          <div>
            <p>{{ messageText(message) }}</p>
          </div>
        </article>
      </div>
    </article>

    <EmptyState
      v-if="!historyGroups.length"
      title="还没有历史会话"
      subtitle="完成第一次咨询后，会话记录会显示在这里。"
    />
  </section>
</template>
