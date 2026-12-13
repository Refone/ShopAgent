import { computed, reactive, ref } from "vue";

import { commerceApi } from "../api";
import { unwrap, unwrapAfterSales } from "../utils/api";
import { useRoute } from "../composables/useRoute";
import { useSession } from "./session";
import { useUi } from "./ui";

const orders = ref([]);
const order = ref(null);
const logistics = ref(null);
const afterSales = ref([]);
const form = reactive({ address: "", kind: "refund", reason: "" });

const { path, navigate } = useRoute();
const orderMatch = computed(() =>
  path.value.match(/^\/me\/orders\/([^/]+)(?:\/(cancel|address|after-sale))?$/),
);
const orderId = computed(() => orderMatch.value?.[1] || "");
const operation = computed(() => orderMatch.value?.[2] || "");
const canCancel = computed(() =>
  ["paid", "pending_shipment"].includes(order.value?.status),
);
const canEditAddress = computed(() =>
  ["paid", "pending_shipment"].includes(order.value?.status),
);
const canApplyAfterSale = computed(
  () => !["cancelled", "refunded"].includes(order.value?.status),
);
const pageTitle = computed(() => {
  if (operation.value === "cancel") return "取消订单";
  if (operation.value === "address") return "修改收货地址";
  if (operation.value === "after-sale") return "申请售后";
  return "订单详情";
});

async function loadOrders() {
  const { session } = useSession();
  orders.value = unwrap(await commerceApi.orders(session.token));
}

async function loadOrder() {
  const { session } = useSession();
  const [orderResult, afterSaleResult] = await Promise.all([
    commerceApi.order(session.token, orderId.value),
    commerceApi.afterSales(session.token, orderId.value),
  ]);
  order.value = unwrap(orderResult);
  afterSales.value = unwrapAfterSales(afterSaleResult);
  form.address = order.value.address || "";
  logistics.value = null;
  if (!operation.value) {
    try {
      logistics.value = unwrap(
        await commerceApi.logistics(session.token, orderId.value),
      );
    } catch {
      /* no logistics yet */
    }
  }
}

async function runWrite(action, successMessage, target) {
  const { loading, error, notice } = useUi();
  loading.value = true;
  error.value = "";
  try {
    await action();
    notice.value = successMessage;
    navigate(target, { keepNotice: true });
  } catch (cause) {
    error.value = cause.message;
  } finally {
    loading.value = false;
  }
}

async function submitCancel() {
  const { session } = useSession();
  if (!confirm(`确认取消订单 ${orderId.value}？此操作会立即生效。`)) return;
  await runWrite(
    async () => unwrap(await commerceApi.cancel(session.token, orderId.value)),
    "订单已取消",
    `/me/orders/${orderId.value}`,
  );
}

async function submitAddress() {
  const { session } = useSession();
  await runWrite(
    async () =>
      unwrap(
        await commerceApi.updateAddress(
          session.token,
          orderId.value,
          form.address,
        ),
      ),
    "收货地址已更新",
    `/me/orders/${orderId.value}`,
  );
}

async function submitAfterSale() {
  const { session } = useSession();
  await runWrite(
    async () =>
      unwrap(
        await commerceApi.createAfterSale(session.token, orderId.value, {
          kind: form.kind,
          reason: form.reason,
        }),
      ),
    "售后申请已提交",
    `/me/orders/${orderId.value}?section=after-sales`,
  );
}

export function useOrders() {
  return {
    orders,
    order,
    logistics,
    afterSales,
    form,
    orderId,
    operation,
    canCancel,
    canEditAddress,
    canApplyAfterSale,
    pageTitle,
    loadOrders,
    loadOrder,
    submitCancel,
    submitAddress,
    submitAfterSale,
  };
}
