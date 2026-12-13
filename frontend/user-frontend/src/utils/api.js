export function unwrap(result) {
  if (!result.success) throw new Error(result.message || "请求失败");
  return result.data;
}

// A missing after-sales record is a normal empty state, not a request error.
export function unwrapAfterSales(result) {
  if (result.code === "AFTER_SALE_NOT_FOUND") return [];
  return unwrap(result);
}
