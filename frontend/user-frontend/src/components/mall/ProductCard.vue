<script setup>
import { productArt } from "../../utils/products";

const props = defineProps({
  product: { type: Object, required: true },
  index: { type: Number, required: true },
});
const emit = defineEmits(["consult"]);
const baseUrl = import.meta.env.BASE_URL;
</script>

<template>
  <article class="mall-card">
    <div class="mall-art" :data-index="String(index + 1).padStart(2, '0')">
      <svg
        role="img"
        :aria-label="`${product.name} 商品插画`"
        viewBox="0 0 320 220"
      >
        <use :href="`${baseUrl}product-sprite.svg#${productArt(product.id)}`" />
      </svg>
    </div>
    <div class="mall-card-body">
      <p>{{ product.category }}</p>
      <h2>{{ product.name }}</h2>
      <div class="mall-card-footer">
        <strong>¥{{ product.price.toFixed(2) }}</strong>
        <button @click="emit('consult', product.id)">
          咨询商品 <span>→</span>
        </button>
      </div>
    </div>
  </article>
</template>
