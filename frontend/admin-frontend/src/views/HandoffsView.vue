<script setup>
import ConversationPanel from "./handoffs/ConversationPanel.vue";
import HandoffQueue from "./handoffs/HandoffQueue.vue";
</script>

<template>
  <section class="handoff-deck">
    <HandoffQueue />
    <ConversationPanel />
  </section>
</template>
