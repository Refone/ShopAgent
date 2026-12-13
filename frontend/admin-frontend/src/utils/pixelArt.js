// Shared 8-bit palette. Single-character keys are used by ASCII pixel maps.
export const PIXEL_PALETTE = {
  K: "#120726",
  D: "#1e1145",
  P: "#3b2a85",
  p: "#6a4bd1",
  C: "#00f0ff",
  c: "#0a8fb0",
  M: "#ff2e88",
  m: "#a3175a",
  Y: "#ffd23f",
  y: "#c98a12",
  G: "#6dff8a",
  g: "#1f9e5a",
  W: "#f4f1ff",
  S: "#f7c59f",
};

// 7x7 console glyphs (full rows, not mirrored).
export const GLYPHS = {
  logo: [
    "KKKKKKK",
    "KCCCCCK",
    "KCKCKCK",
    "KCCCCCK",
    "KKKMKKK",
    ".KMMMK.",
    "KKKKKKK",
  ],
  handoffs: [
    "..KKK..",
    ".KpppK.",
    "KYKSKYK",
    "KYSSSYK",
    "KYSSSYK",
    ".K.KYK.",
    "...KYK.",
  ],
  observability: [
    "K......",
    "K....G.",
    "K..G.G.",
    "K..G.G.",
    "K.GG.GG",
    "KGGGGGG",
    "KKKKKKK",
  ],
  knowledge: [
    "KKKKKK.",
    "KMWWWMK",
    "KMWKWMK",
    "KMWWWMK",
    "KMMMMMK",
    "KMKKKMK",
    "KKKKKKK",
  ],
};

const IDENTICON_TONES = ["C", "M", "Y", "G", "p"];

// Deterministic 6x6 mirrored identicon derived from a string seed.
export function identicon(seed) {
  let hash = 2166136261;
  for (const char of String(seed)) {
    hash ^= char.charCodeAt(0);
    hash = Math.imul(hash, 16777619) >>> 0;
  }
  const tone = IDENTICON_TONES[hash % IDENTICON_TONES.length];
  const rows = [];
  for (let y = 0; y < 6; y++) {
    let row = "";
    for (let x = 0; x < 3; x++) {
      row += (hash >>> (y * 3 + x + 3)) & 1 ? tone : "D";
    }
    rows.push(row);
  }
  return rows;
}
