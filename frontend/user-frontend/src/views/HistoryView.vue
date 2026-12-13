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

const roleTag = (role) =>
  ({ USER: "1P", HUMAN: "OP", SYSTEM: "SYS" })[role] || "AI";
const roleName = (role) =>
  ({ USER: "我", HUMAN: "人工客服", SYSTEM: "系统" })[role] || "AI 客服";
</script>

<template>
  <section class="save-header">
    <div>
      <p class="px-caption">LOAD GAME</p>
      <h1>历史会话</h1>
      <p>按会话开始时间排列，读取存档即可回看当时的完整咨询记录。</p>
    </div>
    <div class="save-meter px-frame">
      <span>SLOTS</span>
      <strong>{{ String(historyGroups.length).padStart(2, "0") }}</strong>
    </div>
  </section>

  <section class="save-list" aria-label="历史会话列表">
    <article
      v-for="(group, index) in historyGroups"
      :key="group.id"
      :class="[
        'save-slot',
        {
          expanded: expandedConversationIds.has(group.id),
          current: group.id === conversationUuid,
        },
      ]"
    >
      <button
        class="save-slot-head"
        :aria-expanded="expandedConversationIds.has(group.id)"
        @click="toggleHistoryGroup(group.id)"
      >
        <span class="slot-no"
          >SLOT<b>{{ String(index + 1).padStart(2, "0") }}</b></span
        >
        <span class="slot-summary">
          <span class="slot-title">
            <strong>{{ group.title }}</strong>
            <em v-if="group.id === conversationUuid">CURRENT</em>
          </span>
          <small>{{ group.preview }}</small>
        </span>
        <span class="slot-count"
          >{{ group.messages.length }} LOG
          <b aria-hidden="true">{{
            expandedConversationIds.has(group.id) ? "▲" : "▼"
          }}</b></span
        >
      </button>

      <ol v-if="expandedConversationIds.has(group.id)" class="save-transcript">
        <li
          v-for="(message, msgIndex) in group.messages"
          :key="msgIndex"
          :class="message.role.toLowerCase()"
        >
          <span class="log-tag" :title="roleName(message.role)">{{
            roleTag(message.role)
          }}</span>
          <span class="sr-only">{{ roleName(message.role) }}：</span>
          <p>{{ messageText(message) }}</p>
        </li>
      </ol>
    </article>

    <EmptyState
      v-if="!historyGroups.length"
      title="还没有历史会话"
      subtitle="完成第一次咨询后，会话记录会显示在这里。"
    />
  </section>
</template>
