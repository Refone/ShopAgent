<script setup>
import { computed, onBeforeUnmount, onMounted } from "vue";

import { GLYPHS } from "../../utils/pixelArt";
import PixelArt from "../common/PixelArt.vue";

const props = defineProps({
  path: { type: String, required: true },
  demoUsers: { type: Array, default: () => [] },
  selectedUser: { type: String, required: true },
  token: { type: String, default: "" },
  resetting: { type: Boolean, default: false },
});
const emit = defineEmits(["navigate", "reset", "select-account"]);

const menuItems = computed(() => [
  {
    key: "1",
    label: "商城",
    code: "SHOP",
    glyph: GLYPHS.shop,
    to: "/mall",
    active: props.path === "/mall",
  },
  {
    key: "2",
    label: "客服",
    code: "COMM",
    glyph: GLYPHS.comm,
    to: "/chat",
    active: props.path === "/chat" || props.path === "/",
  },
  {
    key: "3",
    label: "历史",
    code: "SAVE",
    glyph: GLYPHS.save,
    to: "/history",
    active: props.path === "/history",
  },
  {
    key: "4",
    label: "我的",
    code: "PLAYER",
    glyph: GLYPHS.player,
    to: "/me",
    active: props.path.startsWith("/me"),
  },
]);

// 像素游戏式快捷键：在非输入状态下按 1-4 切换菜单。
function onKeydown(event) {
  if (event.metaKey || event.ctrlKey || event.altKey) return;
  if (event.target.closest?.("input, textarea, select, [contenteditable]"))
    return;
  const item = menuItems.value.find((entry) => entry.key === event.key);
  if (item && !item.active) emit("navigate", item.to);
}

onMounted(() => window.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => window.removeEventListener("keydown", onKeydown));
</script>

<template>
  <aside class="game-menu">
    <button class="cartridge" @click="emit('navigate', '/mall')">
      <span class="cartridge-title">JOJA</span>
      <span class="cartridge-sub">NEON&nbsp;MART</span>
      <span class="cartridge-cn">JoJa 商城</span>
    </button>

    <nav class="menu-list" aria-label="主导航">
      <p class="menu-caption">SELECT STAGE</p>
      <button
        v-for="item in menuItems"
        :key="item.to"
        :class="['menu-item', { active: item.active }]"
        :aria-current="item.active ? 'page' : undefined"
        @click="emit('navigate', item.to)"
      >
        <span class="menu-cursor" aria-hidden="true">▶</span>
        <PixelArt class="menu-glyph" :map="item.glyph" />
        <span class="menu-text">
          <b>{{ item.code }}</b>
          <small>{{ item.label }}</small>
        </span>
        <kbd aria-hidden="true">{{ item.key }}</kbd>
      </button>
    </nav>

    <div class="menu-footer">
      <label class="player-slot">
        <span>1P SELECT</span>
        <select
          :value="selectedUser"
          aria-label="切换体验账号"
          @change="emit('select-account', $event.target.value)"
        >
          <option v-for="user in demoUsers" :key="user.id" :value="user.id">
            {{ user.name }}
          </option>
        </select>
      </label>
      <button
        class="power-reset"
        :disabled="resetting || !token"
        @click="emit('reset')"
      >
        <span aria-hidden="true">⏻</span>
        {{ resetting ? "重置中…" : "重置系统" }}
      </button>
    </div>
  </aside>
</template>
