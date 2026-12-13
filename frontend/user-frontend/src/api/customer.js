import { CUSTOMER_SERVICE_URL, apiFetch } from "./client";

export const customerApi = {
  history: (token) =>
    apiFetch(CUSTOMER_SERVICE_URL, "/api/v1/chat/history", token),
  send: (token, payload) =>
    apiFetch(CUSTOMER_SERVICE_URL, "/api/v1/chat/messages", token, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  resetSystem: (token) =>
    apiFetch(CUSTOMER_SERVICE_URL, "/api/v1/system/reset", token, {
      method: "POST",
    }),
};
