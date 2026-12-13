<script setup>
defineProps({
  conversationMode: { type: String, default: "BOT" },
  serviceLabel: { type: String, default: "" },
  chatState: { type: String, default: "closed" },
});
</script>

<template>
  <section class="chat-intro">
    <div>
      <p class="eyebrow">AI CUSTOMER SERVICE</p>
      <h1>有问题，直接问</h1>
      <p>我会查询订单和规则，说明结果，并带你到正确的业务页面。</p>
    </div>
    <div class="chat-status">
      <span :class="['service-mode', conversationMode.toLowerCase()]">{{
        serviceLabel
      }}</span>
      <span :class="['connection', chatState]">{{
        chatState === "connected" ? "在线" : "连接中"
      }}</span>
    </div>
  </section>
</template>
