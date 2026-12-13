<script setup>
defineProps({
  account: { type: String, required: true },
  isAdmin: { type: Boolean, default: false },
  section: { type: String, required: true },
  role: { type: String, default: "loading" },
  token: { type: String, default: "" },
  resetting: { type: Boolean, default: false },
});
const emit = defineEmits(["reset", "select-section", "select-account"]);
</script>

<template>
  <header class="topbar">
    <div class="brand-group">
      <div class="logo">
        <span>JoJa</span>
        <div><strong>客服后台</strong><small>CONTROL CENTER</small></div>
      </div>
      <button
        class="reset-system"
        :disabled="resetting || !token"
        @click="emit('reset')"
      >
        {{ resetting ? "重置中…" : "重置系统" }}
      </button>
    </div>
    <nav aria-label="后台主导航">
      <button
        v-if="!isAdmin"
        :class="{ active: section === 'handoffs' }"
        :aria-current="section === 'handoffs' ? 'page' : undefined"
        @click="emit('select-section', 'handoffs')"
      >
        人工工作台
      </button>
      <button
        v-if="isAdmin"
        :class="{ active: section === 'observability' }"
        :aria-current="section === 'observability' ? 'page' : undefined"
        @click="emit('select-section', 'observability')"
      >
        监控指标
      </button>
      <button
        v-if="isAdmin"
        :class="{ active: section === 'knowledge' }"
        :aria-current="section === 'knowledge' ? 'page' : undefined"
        @click="emit('select-section', 'knowledge')"
      >
        知识库
      </button>
    </nav>
    <div class="account">
      <select
        :value="account"
        aria-label="切换后台账号"
        @change="emit('select-account', $event.target.value)"
      >
        <option value="admin_001">系统管理员</option>
        <option value="agent_001">客服小周</option>
      </select>
      <small>{{ role || "loading" }}</small>
    </div>
  </header>
</template>
