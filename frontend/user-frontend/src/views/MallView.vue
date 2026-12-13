<script setup>
import EmptyState from "../components/common/EmptyState.vue";
import ProductCard from "../components/mall/ProductCard.vue";
import { useCatalog } from "../stores/catalog";
import { useChat } from "../stores/chat";

const { products } = useCatalog();
const { consultObject } = useChat();
</script>

<template>
  <section class="mall-hero">
    <div>
      <p class="eyebrow">XIAOMAN SELECT</p>
      <h1>挑一件，问清楚</h1>
      <p>
        这里仅展示商品的必要信息。想了解规格、功能或适用场景，直接带着商品去问客服。
      </p>
    </div>
    <span>{{ products.length }} 件精选</span>
  </section>
  <section class="mall-grid" aria-label="精选商品">
    <ProductCard
      v-for="(item, index) in products"
      :key="item.id"
      :product="item"
      :index="index"
      @consult="(id) => consultObject('product', id)"
    />
    <EmptyState
      v-if="!products.length"
      title="暂无商品"
      subtitle="精选商品正在准备中。"
    />
  </section>
</template>
