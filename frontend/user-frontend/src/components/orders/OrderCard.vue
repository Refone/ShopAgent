<script setup>
defineProps({
  order: { type: Object, required: true },
});
const emit = defineEmits(["detail", "consult"]);
</script>

<template>
  <article :class="['quest-card', `status-${order.status}`]">
    <header class="quest-card-head">
      <span class="quest-id">{{ order.id }}</span>
      <b class="quest-status">{{ order.status_label }}</b>
    </header>
    <h3>
      {{ order.items.map((entry) => entry.product_name).join("、") }}
    </h3>
    <dl class="quest-meta">
      <div>
        <dt>DATE</dt>
        <dd>{{ new Date(order.created_at).toLocaleDateString() }}</dd>
      </div>
      <div>
        <dt>REWARD</dt>
        <dd class="gold">¥{{ order.total_amount.toFixed(2) }}</dd>
      </div>
    </dl>
    <div class="quest-actions">
      <button class="px-btn" @click="emit('detail', order.id)">订单详情</button>
      <button class="px-btn px-btn-hot" @click="emit('consult', order.id)">
        咨询订单 <span aria-hidden="true">»</span>
      </button>
    </div>
  </article>
</template>
