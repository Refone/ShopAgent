<script setup>
import { computed } from "vue";

import { productArt, productRarity } from "../../utils/products";

const props = defineProps({
  product: { type: Object, required: true },
  index: { type: Number, required: true },
});
const emit = defineEmits(["consult"]);
const baseUrl = import.meta.env.BASE_URL;
const rarity = computed(() => productRarity(props.product.price));
const serial = computed(() => String(props.index + 1).padStart(3, "0"));
</script>

<template>
  <article :class="['item-card', `rarity-${rarity.tier}`]">
    <header class="item-card-head">
      <span class="item-serial">No.{{ serial }}</span>
      <span class="item-rarity" :aria-label="`稀有度 ${rarity.label}`">
        <b>{{ rarity.label }}</b>
        <i v-for="star in 4" :key="star" :class="{ lit: star <= rarity.stars }"
          >★</i
        >
      </span>
    </header>
    <div class="item-stage">
      <svg
        class="item-sprite"
        role="img"
        :aria-label="`${product.name} 像素图标`"
        viewBox="0 0 32 32"
        shape-rendering="crispEdges"
      >
        <use :href="`${baseUrl}product-sprite.svg#${productArt(product.id)}`" />
      </svg>
    </div>
    <div class="item-info">
      <span class="item-category">{{ product.category }}</span>
      <h2>{{ product.name }}</h2>
    </div>
    <footer class="item-card-foot">
      <strong class="item-price"
        ><span aria-hidden="true" class="coin"></span>¥{{
          product.price.toFixed(2)
        }}</strong
      >
      <button class="px-btn px-btn-hot" @click="emit('consult', product.id)">
        咨询 <kbd>A</kbd>
      </button>
    </footer>
  </article>
</template>
