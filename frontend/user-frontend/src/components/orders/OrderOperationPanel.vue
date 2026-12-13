<script setup>
import { useOrders } from "../../stores/orders";
import { useUi } from "../../stores/ui";

defineProps({
  operation: { type: String, required: true },
});

const {
  order,
  form,
  canCancel,
  canEditAddress,
  canApplyAfterSale,
  submitCancel,
  submitAddress,
  submitAfterSale,
} = useOrders();
const { loading } = useUi();
</script>

<template>
  <section class="operation-layout">
    <article class="panel order-summary">
      <span>{{ order.status_label }}</span>
      <h2>
        {{ order.items.map((item) => item.product_name).join("、") }}
      </h2>
      <p>订单 {{ order.id }} · ¥{{ order.total_amount.toFixed(2) }}</p>
    </article>
    <article v-if="operation === 'cancel'" class="panel operation-panel">
      <h2>确认取消</h2>
      <p>
        {{
          canCancel
            ? "提交前已重新读取订单状态。取消成功后不可恢复。"
            : "订单当前状态不能直接取消。"
        }}
      </p>
      <button
        class="danger"
        :disabled="loading || !canCancel"
        @click="submitCancel"
      >
        确认取消订单
      </button>
    </article>
    <form
      v-else-if="operation === 'address'"
      class="panel operation-panel"
      @submit.prevent="canEditAddress && submitAddress()"
    >
      <h2>新的收货地址</h2>
      <p v-if="!canEditAddress">订单当前状态不能修改收货地址。</p>
      <label
        >详细地址<textarea
          v-model="form.address"
          rows="4"
          minlength="5"
          maxlength="300"
          required
          :disabled="!canEditAddress"
        /></label
      ><button :disabled="loading || !canEditAddress">保存地址</button>
    </form>
    <form
      v-else
      class="panel operation-panel"
      @submit.prevent="canApplyAfterSale && submitAfterSale()"
    >
      <h2>售后信息</h2>
      <p v-if="!canApplyAfterSale">该订单当前不能发起售后申请。</p>
      <label
        >售后类型<select v-model="form.kind" :disabled="!canApplyAfterSale">
          <option value="refund">仅退款</option>
          <option value="return">退货退款</option>
          <option value="exchange">换货</option>
        </select></label
      ><label
        >问题描述<textarea
          v-model="form.reason"
          rows="5"
          minlength="2"
          maxlength="300"
          placeholder="请说明实际情况"
          required
          :disabled="!canApplyAfterSale"
        /></label
      ><button :disabled="loading || !canApplyAfterSale">提交售后申请</button>
    </form>
  </section>
</template>
