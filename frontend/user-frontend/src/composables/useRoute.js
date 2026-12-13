import { computed, ref } from "vue";

import { useUi } from "../stores/ui";

// 部署在子路径时（vite base 非 "/"，如 /shopagent/user/），页面路由和静态资源都要带 base
// 前缀：location.pathname 里含前缀，navigate 也要把前缀写回地址栏。
const baseUrl = import.meta.env.BASE_URL;
const stripBase = (pathname) =>
  baseUrl !== "/" && pathname.startsWith(baseUrl)
    ? `/${pathname.slice(baseUrl.length)}`
    : pathname;
const readRoute = () => `${stripBase(location.pathname)}${location.search}`;

const route = ref(readRoute());
const path = computed(() => route.value.split("?")[0]);
const query = computed(
  () => new URLSearchParams(route.value.split("?")[1] || ""),
);
let listening = false;

function onPopState() {
  route.value = readRoute();
}

function start() {
  if (listening) return;
  window.addEventListener("popstate", onPopState);
  listening = true;
}

function stop() {
  window.removeEventListener("popstate", onPopState);
  listening = false;
}

function navigate(to, { keepNotice = false } = {}) {
  if (!keepNotice) useUi().notice.value = "";
  history.pushState({}, "", `${baseUrl.replace(/\/$/, "")}${to}`);
  route.value = readRoute();
}

export function useRoute() {
  return { route, path, query, navigate, start, stop };
}
