<script setup>
import { computed } from "vue";

import EmptyState from "../components/common/EmptyState.vue";
import PixelArt from "../components/common/PixelArt.vue";
import OrderCard from "../components/orders/OrderCard.vue";
import { useRoute } from "../composables/useRoute";
import { useChat } from "../stores/chat";
import { useOrders } from "../stores/orders";
import { useSession } from "../stores/session";
import { AVATARS } from "../utils/pixelArt";

const { navigate } = useRoute();
const { session, selectedProfile, selectedUser } = useSession();
const { orders } = useOrders();
const { consultObject } = useChat();

const totalSpent = computed(() =>
  orders.value.reduce((sum, item) => sum + (item.total_amount || 0), 0),
);
const activeCount = computed(
  () =>
    orders.value.filter(
      (item) => !["cancelled", "refunded", "completed"].includes(item.status),
    ).length,
);
const stats = computed(() => [
  { key: "QST", label: "订单", value: orders.value.length, max: 10 },
  { key: "ACT", label: "进行中", value: activeCount.value, max: 10 },
  {
    key: "GLD",
    label: "累计消费",
    value: `¥${totalSpent.value.toFixed(0)}`,
    ratio: Math.min(totalSpent.value / 5000, 1),
  },
]);
</script>

<template>
  <section class="character-sheet">
    <div class="character-portrait px-frame">
      <PixelArt :map="AVATARS.player" mirror label="玩家像素头像" />
      <span class="portrait-tag">1P</span>
    </div>
    <div class="character-info">
      <p class="px-caption">PLAYER STATUS</p>
      <h1>{{ session.user?.display_name || "我的" }}</h1>
      <p class="character-class">
        <b>CLASS</b>{{ selectedProfile?.membership || "普通会员" }} <b>ID</b
        >{{ selectedUser }}
      </p>
      <ul class="stat-bars">
        <li v-for="stat in stats" :key="stat.key">
          <span class="stat-key">{{ stat.key }}</span>
          <span class="stat-label">{{ stat.label }}</span>
          <span class="stat-bar" aria-hidden="true"
            ><i
              :style="{
                width: `${
                  (stat.ratio ?? Math.min(stat.value / stat.max, 1)) * 100
                }%`,
              }"
            ></i
          ></span>
          <strong>{{ stat.value }}</strong>
        </li>
      </ul>
    </div>
  </section>

  <header class="quest-log-head">
    <div>
      <p class="px-caption">QUEST LOG</p>
      <h2>我的订单</h2>
      <p>查看订单详情，并在具体订单内处理取消、地址与售后。</p>
    </div>
    <span class="quest-total">{{ orders.length }} 笔</span>
  </header>
  <section class="quest-list">
    <OrderCard
      v-for="item in orders"
      :key="item.id"
      :order="item"
      @detail="(id) => navigate(`/me/orders/${id}`)"
      @consult="(id) => consultObject('order', id)"
    />
  </section>
  <EmptyState
    v-if="!orders.length"
    title="暂无订单"
    subtitle="当前账号还没有订单记录。"
  />
</template>
