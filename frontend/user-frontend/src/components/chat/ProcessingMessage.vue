<script setup>
import { AVATARS } from "../../utils/pixelArt";
import PixelArt from "../common/PixelArt.vue";

defineProps({
  state: { type: String, default: "idle" },
  message: { type: String, default: "" },
});
</script>

<template>
  <article
    v-if="message"
    :class="['dialog-message', 'ai', 'processing', state]"
    role="status"
    aria-live="polite"
  >
    <div class="dialog-portrait">
      <PixelArt :map="AVATARS.ai" mirror />
    </div>
    <div class="dialog-body">
      <span class="dialog-name">AI-UNIT</span>
      <div class="dialog-bubble">
        <span v-if="state === 'active'" class="loading-bar" aria-hidden="true">
          <i></i><i></i><i></i><i></i><i></i>
        </span>
        <span v-else class="fail-mark" aria-hidden="true">!</span>
        <span>{{ message }}</span>
      </div>
    </div>
  </article>
</template>
