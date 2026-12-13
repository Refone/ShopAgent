<script setup>
const emit = defineEmits(["pick"]);
const suggestions = [
  "我的订单什么时候发货？",
  "我想取消订单",
  "我想了解平台售后规则",
];
</script>

<template>
  <div class="empty-chat">
    <strong>可以试试</strong>
    <button
      v-for="suggestion in suggestions"
      :key="suggestion"
      @click="emit('pick', suggestion)"
    >
      {{ suggestion }}
    </button>
  </div>
</template>
