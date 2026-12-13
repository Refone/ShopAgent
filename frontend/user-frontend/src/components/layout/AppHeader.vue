<script setup>
import { computed } from "vue";

const props = defineProps({
  path: { type: String, required: true },
  demoUsers: { type: Array, default: () => [] },
  selectedUser: { type: String, required: true },
  token: { type: String, default: "" },
  resetting: { type: Boolean, default: false },
});
const emit = defineEmits(["navigate", "reset", "select-account"]);

const navItems = computed(() => [
  { label: "商城", to: "/mall", active: props.path === "/mall" },
  {
    label: "客服",
    to: "/chat",
    active: props.path === "/chat" || props.path === "/",
  },
  { label: "历史", to: "/history", active: props.path === "/history" },
  { label: "我的", to: "/me", active: props.path.startsWith("/me") },
]);
</script>

<template>
  <header class="topbar">
    <div class="brand-group">
      <button class="brand" @click="emit('navigate', '/mall')">
        <span>JoJa</span> 商城
      </button>
      <button
        class="reset-system"
        :disabled="resetting || !token"
        @click="emit('reset')"
      >
        {{ resetting ? "重置中…" : "重置系统" }}
      </button>
    </div>
    <nav aria-label="主导航">
      <button
        v-for="item in navItems"
        :key="item.to"
        :class="{ active: item.active }"
        :aria-current="item.active ? 'page' : undefined"
        @click="emit('navigate', item.to)"
      >
        {{ item.label }}
      </button>
    </nav>
    <div class="account">
      <select
        :value="selectedUser"
        aria-label="切换体验账号"
        @change="emit('select-account', $event.target.value)"
      >
        <option v-for="user in demoUsers" :key="user.id" :value="user.id">
          {{ user.name }}
        </option>
      </select>
    </div>
  </header>
</template>
