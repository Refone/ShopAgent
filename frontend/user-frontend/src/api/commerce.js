import {
  ECOMMERCE_SERVICE_URL,
  apiFetch,
  newId,
  parseResponse,
} from "./client";

export async function login(userId) {
  return parseResponse(
    await fetch(`${ECOMMERCE_SERVICE_URL}/api/v1/auth/demo-token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userId, role: "user" }),
    }),
  );
}

export async function listDemoUsers() {
  return parseResponse(
    await fetch(`${ECOMMERCE_SERVICE_URL}/api/v1/demo/users`),
  );
}

export const commerceApi = {
  orders: (token) => apiFetch(ECOMMERCE_SERVICE_URL, "/api/v1/orders", token),
  products: (token) =>
    apiFetch(ECOMMERCE_SERVICE_URL, "/api/v1/products", token),
  order: (token, id) =>
    apiFetch(
      ECOMMERCE_SERVICE_URL,
      `/api/v1/orders/${encodeURIComponent(id)}`,
      token,
    ),
  logistics: (token, id) =>
    apiFetch(
      ECOMMERCE_SERVICE_URL,
      `/api/v1/orders/${encodeURIComponent(id)}/logistics`,
      token,
    ),
  afterSales: (token, orderId = "") =>
    apiFetch(
      ECOMMERCE_SERVICE_URL,
      `/api/v1/after-sales${orderId ? `?order_id=${encodeURIComponent(orderId)}` : ""}`,
      token,
    ),
  cancel: (token, id) =>
    apiFetch(
      ECOMMERCE_SERVICE_URL,
      `/api/v1/orders/${encodeURIComponent(id)}/cancel`,
      token,
      {
        method: "POST",
        headers: { "Idempotency-Key": newId("cancel") },
      },
    ),
  updateAddress: (token, id, address) =>
    apiFetch(
      ECOMMERCE_SERVICE_URL,
      `/api/v1/orders/${encodeURIComponent(id)}/address`,
      token,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": newId("address"),
        },
        body: JSON.stringify({ address }),
      },
    ),
  createAfterSale: (token, id, payload) =>
    apiFetch(
      ECOMMERCE_SERVICE_URL,
      `/api/v1/orders/${encodeURIComponent(id)}/after-sales`,
      token,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": newId("after_sale"),
        },
        body: JSON.stringify(payload),
      },
    ),
};
