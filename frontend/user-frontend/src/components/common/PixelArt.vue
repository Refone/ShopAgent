<script setup>
import { computed } from "vue";

import { PIXEL_PALETTE } from "../../utils/pixelArt";

const props = defineProps({
  map: { type: Array, required: true },
  mirror: { type: Boolean, default: false },
  label: { type: String, default: "" },
});

const rows = computed(() =>
  props.mirror
    ? props.map.map((row) => row + [...row].reverse().join(""))
    : props.map,
);
const width = computed(() => Math.max(...rows.value.map((row) => row.length)));
// Run-length encode each row into horizontal rects to keep the DOM small.
const rects = computed(() => {
  const out = [];
  rows.value.forEach((row, y) => {
    let x = 0;
    while (x < row.length) {
      const fill = PIXEL_PALETTE[row[x]];
      if (!fill) {
        x++;
        continue;
      }
      let end = x;
      while (end < row.length && row[end] === row[x]) end++;
      out.push({ x, y, w: end - x, fill });
      x = end;
    }
  });
  return out;
});
</script>

<template>
  <svg
    class="pixel-art"
    :viewBox="`0 0 ${width} ${rows.length}`"
    shape-rendering="crispEdges"
    :role="label ? 'img' : undefined"
    :aria-label="label || undefined"
    :aria-hidden="label ? undefined : 'true'"
  >
    <rect
      v-for="(rect, index) in rects"
      :key="index"
      :x="rect.x"
      :y="rect.y"
      :width="rect.w"
      height="1"
      :fill="rect.fill"
    />
  </svg>
</template>
