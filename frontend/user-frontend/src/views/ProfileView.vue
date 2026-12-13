<script setup>
import EmptyState from "../components/common/EmptyState.vue";
import OrderCard from "../components/orders/OrderCard.vue";
import { useRoute } from "../composables/useRoute";
import { useChat } from "../stores/chat";
import { useOrders } from "../stores/orders";
import { useSession } from "../stores/session";

const { navigate } = useRoute();
const { session, selectedProfile, selectedUser } = useSession();
const { orders } = useOrders();
const { consultObject } = useChat();
</script>

<template>
  <section class="profile-card">
    <div class="profile-avatar">
      {{ session.user?.display_name?.slice(0, 1) || "我" }}
    </div>
    <div>
      <p class="eyebrow">MEMBER CENTER</p>
      <h1>{{ session.user?.display_name || "我的" }}</h1>
      <p>
        {{ selectedProfile?.membership || "普通会员" }} ·
        {{ selectedUser }}
      </p>
    </div>
  </section>
  <header class="section-header">
    <div>
      <h2>我的订单</h2>
      <p>查看订单详情，并在具体订单内处理取消、地址与售后。</p>
    </div>
    <span>{{ orders.length }} 笔</span>
  </header>
  <section class="card-list">
    <OrderCard
      v-for="item in orders"
      :key="item.id"
      :order="item"
      @detail="(id) => navigate(`/me/orders/${id}`)"
      @consult="(id) => consultObject('order', id)"
    />
    <EmptyState
      v-if="!orders.length"
      title="暂无订单"
      subtitle="当前账号还没有订单记录。"
    />
  </section>
</template>
