<script setup>
import { nextTick, onMounted, ref, watch } from "vue";

import { useRoute } from "../../composables/useRoute";
import { useOrders } from "../../stores/orders";
import {
  afterSaleKind,
  afterSaleStatus,
  logisticsStatus,
} from "../../utils/labels";

const { navigate, query } = useRoute();
const {
  order,
  logistics,
  afterSales,
  operation,
  canCancel,
  canEditAddress,
  canApplyAfterSale,
} = useOrders();

const afterSalesPanel = ref(null);

async function scrollToAfterSales() {
  if (operation.value || query.value.get("section") !== "after-sales") return;
  await nextTick();
  afterSalesPanel.value?.scrollIntoView({
    behavior: "smooth",
    block: "center",
  });
}

onMounted(scrollToAfterSales);
watch([() => order.value?.id, afterSales], scrollToAfterSales, {
  flush: "post",
});
</script>

<template>
  <section class="detail-grid">
    <article class="panel wide">
      <h2>商品信息</h2>
      <div v-for="item in order.items" :key="item.product_id" class="line-item">
        <span
          ><strong>{{ item.product_name }}</strong
          ><small>{{ item.product_id }} · ×{{ item.quantity }}</small></span
        ><b>¥{{ (item.unit_price * item.quantity).toFixed(2) }}</b>
      </div>
      <div class="total">
        <span>实付款</span><strong>¥{{ order.total_amount.toFixed(2) }}</strong>
      </div>
    </article>
    <article class="panel">
      <h2>收货地址</h2>
      <p>{{ order.address }}</p>
      <button
        v-if="canEditAddress"
        class="text-button"
        @click="navigate(`/me/orders/${order.id}/address`)"
      >
        修改地址 →</button
      ><small v-else>当前订单状态不可修改</small>
    </article>
    <article class="panel">
      <h2>物流信息</h2>
      <template v-if="logistics"
        ><strong>{{ logisticsStatus(logistics.status) }}</strong>
        <p>{{ logistics.company }} · {{ logistics.tracking_number }}</p>
        <small>{{ logistics.latest_event }}</small></template
      >
      <p v-else>暂时没有物流信息</p>
    </article>
    <article ref="afterSalesPanel" class="panel wide after-sales-panel">
      <div class="panel-title">
        <h2>售后记录</h2>
        <button
          v-if="canApplyAfterSale"
          @click="navigate(`/me/orders/${order.id}/after-sale`)"
        >
          申请售后
        </button>
      </div>
      <div v-for="item in afterSales" :key="item.id" class="after-sale-row">
        <span class="status-pill">{{ afterSaleStatus(item.status) }}</span>
        <div>
          <strong>{{ afterSaleKind(item.kind) }}</strong>
          <p>{{ item.reason }}</p>
          <small
            >{{ item.id }} ·
            {{ new Date(item.created_at).toLocaleString() }}</small
          >
        </div>
      </div>
      <p v-if="!afterSales.length" class="muted">该订单暂无售后记录。</p>
    </article>
    <article class="panel actions wide">
      <h2>订单操作</h2>
      <button
        v-if="canCancel"
        class="danger-outline"
        @click="navigate(`/me/orders/${order.id}/cancel`)"
      >
        取消订单</button
      ><span v-else class="muted">当前没有其他可用操作</span>
    </article>
  </section>
</template>
