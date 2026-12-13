<script setup>
defineProps({
  order: { type: Object, required: true },
});
const emit = defineEmits(["detail", "consult"]);
</script>

<template>
  <article class="order-card">
    <div class="order-meta">
      <span>{{ order.id }}</span
      ><b>{{ order.status_label }}</b>
    </div>
    <h3>
      {{ order.items.map((entry) => entry.product_name).join("、") }}
    </h3>
    <div class="order-footer">
      <span>{{ new Date(order.created_at).toLocaleDateString() }}</span
      ><strong>¥{{ order.total_amount.toFixed(2) }}</strong>
    </div>
    <div class="order-actions">
      <button class="order-detail" @click="emit('detail', order.id)">
        订单详情
      </button>
      <button class="consult-order" @click="emit('consult', order.id)">
        咨询订单 <span>→</span>
      </button>
    </div>
  </article>
</template>
