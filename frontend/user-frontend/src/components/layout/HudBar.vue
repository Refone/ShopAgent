<script setup>
defineProps({
  stage: { type: Object, required: true },
  playerName: { type: String, default: "" },
  chatState: { type: String, default: "closed" },
  loading: { type: Boolean, default: false },
});
</script>

<template>
  <header class="hud-bar">
    <div class="hud-stage">
      <span class="hud-stage-no">{{ stage.no }}</span>
      <strong>{{ stage.code }}</strong>
      <small>{{ stage.title }}</small>
    </div>
    <div class="hud-meters">
      <span
        :class="['hud-led', chatState === 'connected' ? 'on' : 'warn']"
        :title="chatState"
      >
        LINK {{ chatState === "connected" ? "ON" : "…" }}
      </span>
      <span :class="['hud-led', loading ? 'busy' : 'idle']">
        {{ loading ? "LOADING" : "READY" }}
      </span>
      <span class="hud-player"> <b>1P</b>{{ playerName || "PLAYER" }} </span>
    </div>
  </header>
</template>
