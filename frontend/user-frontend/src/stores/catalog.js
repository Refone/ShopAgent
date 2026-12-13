import { ref } from "vue";

import { commerceApi } from "../api";
import { useSession } from "./session";
import { MALL_PRODUCT_IDS } from "../utils/products";
import { unwrap } from "../utils/api";

const products = ref([]);

async function loadProducts() {
  const { session } = useSession();
  const catalog = unwrap(await commerceApi.products(session.token));
  products.value = catalog.filter((product) =>
    MALL_PRODUCT_IDS.has(product.id),
  );
}

export function useCatalog() {
  return { products, loadProducts };
}
