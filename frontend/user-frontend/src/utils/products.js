// Product IDs shown in the curated mall grid.
export const MALL_PRODUCT_IDS = new Set([
  "PRODUCT_001",
  "PRODUCT_002",
  "PRODUCT_003",
  "PRODUCT_004",
  "PRODUCT_005",
]);

// Map a product ID to its sprite symbol in public/product-sprite.svg.
export function productArt(productId) {
  return (
    {
      PRODUCT_001: "headphones",
      PRODUCT_002: "earbuds",
      PRODUCT_003: "watch",
      PRODUCT_004: "keyboard",
      PRODUCT_005: "mouse",
    }[productId] || "headphones"
  );
}
