<script setup>
import { computed, nextTick, onMounted, ref, watch } from "vue";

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
const LOGISTICS_STEPS = ["pending", "picked_up", "in_transit", "delivered"];
const logisticsTrack = computed(() => {
  const current = LOGISTICS_STEPS.indexOf(logistics.value?.status);
  return LOGISTICS_STEPS.map((status, index) => ({
    status,
    label: logisticsStatus(status),
    done: current >= 0 && index <= current,
    current: index === current,
  }));
});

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
  <section class="quest-grid">
    <article class="px-panel quest-items">
      <h2 class="panel-tab">ITEMS<span>商品信息</span></h2>
      <ul class="loot-list">
        <li v-for="item in order.items" :key="item.product_id">
          <span
            ><strong>{{ item.product_name }}</strong
            ><small>{{ item.product_id }} · ×{{ item.quantity }}</small></span
          ><b>¥{{ (item.unit_price * item.quantity).toFixed(2) }}</b>
        </li>
      </ul>
      <div class="loot-total">
        <span>TOTAL · 实付款</span
        ><strong>¥{{ order.total_amount.toFixed(2) }}</strong>
      </div>
    </article>

    <article class="px-panel">
      <h2 class="panel-tab">MAP<span>收货地址</span></h2>
      <p class="address-text">{{ order.address }}</p>
      <button
        v-if="canEditAddress"
        class="px-btn"
        @click="navigate(`/me/orders/${order.id}/address`)"
      >
        修改地址 »
      </button>
      <small v-else class="muted">当前订单状态不可修改</small>
    </article>

    <article class="px-panel">
      <h2 class="panel-tab">ROUTE<span>物流信息</span></h2>
      <template v-if="logistics">
        <ol
          :class="[
            'route-track',
            { exception: logistics.status === 'exception' },
          ]"
        >
          <li
            v-for="step in logisticsTrack"
            :key="step.status"
            :class="{ done: step.done, current: step.current }"
          >
            <i aria-hidden="true"></i><span>{{ step.label }}</span>
          </li>
        </ol>
        <strong class="route-status">{{
          logisticsStatus(logistics.status)
        }}</strong>
        <p>{{ logistics.company }} · {{ logistics.tracking_number }}</p>
        <small class="muted">{{ logistics.latest_event }}</small>
      </template>
      <p v-else class="muted">暂时没有物流信息</p>
    </article>

    <article ref="afterSalesPanel" class="px-panel quest-wide">
      <div class="panel-row">
        <h2 class="panel-tab">SUPPORT<span>售后记录</span></h2>
        <button
          v-if="canApplyAfterSale"
          class="px-btn px-btn-hot"
          @click="navigate(`/me/orders/${order.id}/after-sale`)"
        >
          申请售后
        </button>
      </div>
      <div v-for="item in afterSales" :key="item.id" class="support-row">
        <span class="status-chip">{{ afterSaleStatus(item.status) }}</span>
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

    <article class="px-panel quest-wide danger-zone">
      <h2 class="panel-tab">COMMAND<span>订单操作</span></h2>
      <button
        v-if="canCancel"
        class="px-btn px-btn-danger"
        @click="navigate(`/me/orders/${order.id}/cancel`)"
      >
        取消订单
      </button>
      <span v-else class="muted">当前没有其他可用操作</span>
    </article>
  </section>
</template>
