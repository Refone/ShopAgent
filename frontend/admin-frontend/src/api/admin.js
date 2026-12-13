import {
  AI_SERVICE_URL,
  CUSTOMER_SERVICE_URL,
  ECOMMERCE_SERVICE_URL,
  apiFetch,
} from "./client";

export const adminApi = {
  handoffs: (token) =>
    apiFetch(CUSTOMER_SERVICE_URL, "/api/v1/handoffs", token),
  messages: (token, id) =>
    apiFetch(CUSTOMER_SERVICE_URL, `/api/v1/handoffs/${id}/messages`, token),
  accept: (token, id) =>
    apiFetch(CUSTOMER_SERVICE_URL, `/api/v1/handoffs/${id}/accept`, token, {
      method: "POST",
    }),
  reply: (token, id, text) =>
    apiFetch(CUSTOMER_SERVICE_URL, `/api/v1/handoffs/${id}/messages`, token, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    }),
  resolve: (token, id) =>
    apiFetch(CUSTOMER_SERVICE_URL, `/api/v1/handoffs/${id}/resolve`, token, {
      method: "POST",
    }),
  serviceMetrics: (token) =>
    apiFetch(CUSTOMER_SERVICE_URL, "/api/v1/admin/metrics", token),
  commerceSummary: (token) =>
    apiFetch(ECOMMERCE_SERVICE_URL, "/api/v1/admin/summary", token),
  aiMetrics: (token) =>
    apiFetch(AI_SERVICE_URL, "/api/v1/admin/metrics", token),
  runs: (token) => apiFetch(AI_SERVICE_URL, "/api/v1/runs", token),
  run: (token, id) => apiFetch(AI_SERVICE_URL, `/api/v1/runs/${id}`, token),
  knowledgeList: (token) =>
    apiFetch(AI_SERVICE_URL, "/api/v1/knowledge", token),
  uploadKnowledge: (token, file) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiFetch(AI_SERVICE_URL, "/api/v1/knowledge/upload", token, {
      method: "POST",
      body: formData,
    });
  },
  resetSystem: (token) =>
    apiFetch(CUSTOMER_SERVICE_URL, "/api/v1/system/reset", token, {
      method: "POST",
    }),
};
