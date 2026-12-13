<script setup>
import OrderDetailGrid from "../components/orders/OrderDetailGrid.vue";
import OrderOperationPanel from "../components/orders/OrderOperationPanel.vue";
import { useRoute } from "../composables/useRoute";
import { useOrders } from "../stores/orders";

const { navigate } = useRoute();
const { order, operation, pageTitle } = useOrders();
</script>

<template>
  <header class="page-header">
    <div>
      <button
        class="back"
        @click="navigate(operation ? `/me/orders/${order.id}` : '/me')"
      >
        ← 返回
      </button>
      <p class="eyebrow">{{ order.id }}</p>
      <h1>{{ pageTitle }}</h1>
    </div>
    <span class="status-pill">{{ order.status_label }}</span>
  </header>

  <OrderDetailGrid v-if="!operation" />
  <OrderOperationPanel v-else :operation="operation" />
</template>
