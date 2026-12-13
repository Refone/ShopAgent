<script setup>
const emit = defineEmits(["pick"]);
const suggestions = [
  "我的订单什么时候发货？",
  "我想取消订单",
  "我想了解平台售后规则",
];
</script>

<template>
  <div class="boot-screen">
    <pre class="boot-log" aria-hidden="true">
JOJA-OS v8.0 ......... OK
LINK CUSTOMER SERVICE  OK
LOAD ORDER DATABASE .. OK</pre
    >
    <p class="boot-title">PRESS START</p>
    <p class="boot-sub">选择一个任务开始，或直接在下方输入问题</p>
    <div class="boot-menu">
      <button
        v-for="(suggestion, index) in suggestions"
        :key="suggestion"
        @click="emit('pick', suggestion)"
      >
        <span aria-hidden="true">▶</span>
        <small>QUEST {{ index + 1 }}</small>
        {{ suggestion }}
      </button>
    </div>
  </div>
</template>
