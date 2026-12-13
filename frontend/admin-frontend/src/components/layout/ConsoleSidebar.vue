<script setup>
import { computed } from "vue";

import { GLYPHS } from "../../utils/pixelArt";
import PixelArt from "../common/PixelArt.vue";

const props = defineProps({
  account: { type: String, required: true },
  isAdmin: { type: Boolean, default: false },
  section: { type: String, required: true },
  role: { type: String, default: "loading" },
  token: { type: String, default: "" },
  resetting: { type: Boolean, default: false },
});
const emit = defineEmits(["reset", "select-section", "select-account"]);

const sections = computed(() =>
  props.isAdmin
    ? [
        {
          id: "observability",
          code: "MONITOR",
          label: "监控指标",
          glyph: GLYPHS.observability,
        },
        {
          id: "knowledge",
          code: "DATABANK",
          label: "知识库",
          glyph: GLYPHS.knowledge,
        },
      ]
    : [
        {
          id: "handoffs",
          code: "HANDOFF",
          label: "人工工作台",
          glyph: GLYPHS.handoffs,
        },
      ],
);
</script>

<template>
  <aside class="console-sidebar">
    <div class="console-logo">
      <PixelArt :map="GLYPHS.logo" />
      <div>
        <strong>JOJA</strong>
        <small>CONTROL ROOM</small>
        <span>客服后台</span>
      </div>
    </div>

    <nav class="console-nav" aria-label="后台主导航">
      <p class="console-caption">// MODULES</p>
      <button
        v-for="item in sections"
        :key="item.id"
        :class="{ active: section === item.id }"
        :aria-current="section === item.id ? 'page' : undefined"
        @click="emit('select-section', item.id)"
      >
        <PixelArt class="nav-glyph" :map="item.glyph" />
        <span
          ><b>{{ item.code }}</b
          ><small>{{ item.label }}</small></span
        >
        <i aria-hidden="true"></i>
      </button>
    </nav>

    <div class="console-operator">
      <p class="console-caption">// OPERATOR</p>
      <select
        :value="account"
        aria-label="切换后台账号"
        @change="emit('select-account', $event.target.value)"
      >
        <option value="admin_001">系统管理员</option>
        <option value="agent_001">客服小周</option>
      </select>
      <span class="role-badge">ROLE: {{ role || "loading" }}</span>
      <button
        class="console-reset"
        :disabled="resetting || !token"
        @click="emit('reset')"
      >
        ⏻ {{ resetting ? "重置中…" : "重置系统" }}
      </button>
    </div>
  </aside>
</template>
