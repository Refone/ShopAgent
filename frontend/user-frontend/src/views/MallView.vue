<script setup>
import EmptyState from "../components/common/EmptyState.vue";
import PixelArt from "../components/common/PixelArt.vue";
import ProductCard from "../components/mall/ProductCard.vue";
import { useCatalog } from "../stores/catalog";
import { useChat } from "../stores/chat";
import { AVATARS } from "../utils/pixelArt";

const { products } = useCatalog();
const { consultObject } = useChat();
</script>

<template>
  <section class="shop-scene">
    <div class="npc-booth">
      <div class="npc-portrait px-frame">
        <PixelArt :map="AVATARS.merchant" mirror label="商店老板像素头像" />
      </div>
      <span class="npc-name">SHOPKEEPER</span>
    </div>
    <div class="dialog-box px-frame">
      <p class="dialog-speaker">店主 · XIAOMAN</p>
      <h1>欢迎光临！挑一件，问清楚。</h1>
      <p>
        这里只展示道具的必要信息。想了解规格、功能或适用场景，选中道具按
        <kbd>A</kbd> 带它去问客服。
      </p>
      <span class="dialog-next" aria-hidden="true">▼</span>
    </div>
    <div class="shop-counter px-frame">
      <span>ITEMS</span>
      <strong>×{{ String(products.length).padStart(2, "0") }}</strong>
    </div>
  </section>

  <section class="item-grid" aria-label="精选商品">
    <ProductCard
      v-for="(item, index) in products"
      :key="item.id"
      :product="item"
      :index="index"
      @consult="(id) => consultObject('product', id)"
    />
  </section>
  <EmptyState
    v-if="!products.length"
    title="暂无商品"
    subtitle="精选商品正在准备中。"
  />
</template>
