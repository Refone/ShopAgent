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
  <section class="command-layout">
    <article class="px-panel command-target">
      <h2 class="panel-tab">TARGET</h2>
      <span :class="['status-chip', `status-${order.status}`]">{{
        order.status_label
      }}</span>
      <h3>
        {{ order.items.map((item) => item.product_name).join("、") }}
      </h3>
      <p>订单 {{ order.id }}</p>
      <strong class="gold">¥{{ order.total_amount.toFixed(2) }}</strong>
    </article>

    <article
      v-if="operation === 'cancel'"
      class="px-panel command-dialog warning"
    >
      <h2 class="panel-tab">CONFIRM?</h2>
      <p class="command-title">确认取消订单</p>
      <p>
        {{
          canCancel
            ? "提交前已重新读取订单状态。取消成功后不可恢复。"
            : "订单当前状态不能直接取消。"
        }}
      </p>
      <div class="command-buttons">
        <button
          class="px-btn px-btn-danger"
          :disabled="loading || !canCancel"
          @click="submitCancel"
        >
          ▶ 确认取消订单
        </button>
      </div>
    </article>

    <form
      v-else-if="operation === 'address'"
      class="px-panel command-dialog"
      @submit.prevent="canEditAddress && submitAddress()"
    >
      <h2 class="panel-tab">EDIT MAP</h2>
      <p class="command-title">新的收货地址</p>
      <p v-if="!canEditAddress" class="muted">订单当前状态不能修改收货地址。</p>
      <label class="px-field"
        ><span>详细地址</span
        ><textarea
          v-model="form.address"
          rows="4"
          minlength="5"
          maxlength="300"
          required
          :disabled="!canEditAddress"
        />
      </label>
      <div class="command-buttons">
        <button
          class="px-btn px-btn-hot"
          :disabled="loading || !canEditAddress"
        >
          ▶ 保存地址
        </button>
      </div>
    </form>

    <form
      v-else
      class="px-panel command-dialog"
      @submit.prevent="canApplyAfterSale && submitAfterSale()"
    >
      <h2 class="panel-tab">SUPPORT</h2>
      <p class="command-title">售后信息</p>
      <p v-if="!canApplyAfterSale" class="muted">
        该订单当前不能发起售后申请。
      </p>
      <label class="px-field"
        ><span>售后类型</span
        ><select v-model="form.kind" :disabled="!canApplyAfterSale">
          <option value="refund">仅退款</option>
          <option value="return">退货退款</option>
          <option value="exchange">换货</option>
        </select></label
      >
      <label class="px-field"
        ><span>问题描述</span
        ><textarea
          v-model="form.reason"
          rows="5"
          minlength="2"
          maxlength="300"
          placeholder="请说明实际情况"
          required
          :disabled="!canApplyAfterSale"
        />
      </label>
      <div class="command-buttons">
        <button
          class="px-btn px-btn-hot"
          :disabled="loading || !canApplyAfterSale"
        >
          ▶ 提交售后申请
        </button>
      </div>
    </form>
  </section>
</template>
