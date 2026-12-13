import { computed, reactive, ref } from "vue";

import { customerApi, listDemoUsers, login } from "../api";
import { createRealtimeConnection } from "../api/realtime";
import { useUi } from "./ui";

const session = reactive({
  token: localStorage.getItem("customer_token") || "",
  user: null,
});
const demoUsers = ref([]);
const selectedUser = ref(localStorage.getItem("customer_id") || "user_001");
const selectedProfile = computed(() =>
  demoUsers.value.find((user) => user.id === selectedUser.value),
);
const resetting = ref(false);
let realtime;

async function loadDemoUsers() {
  demoUsers.value = await listDemoUsers().catch(() => []);
}

async function authenticate() {
  const result = await login(selectedUser.value);
  session.token = result.access_token;
  session.user = result;
  localStorage.setItem("customer_token", session.token);
  localStorage.setItem("customer_id", selectedUser.value);
  return result;
}

function connectRealtime(handlers = {}) {
  realtime?.close();
  realtime = createRealtimeConnection(session.token, handlers);
}

function disconnectRealtime() {
  realtime?.close();
  realtime = undefined;
}

async function resetSystem() {
  const { error, notice } = useUi();
  if (!session.token || resetting.value) return;
  if (!confirm("确认重置系统？所有演示数据将恢复到初始状态。")) return;
  resetting.value = true;
  error.value = "";
  try {
    await customerApi.resetSystem(session.token);
    notice.value = "系统已重置，正在刷新…";
    setTimeout(() => window.location.reload(), 600);
  } catch (cause) {
    error.value = `重置失败：${cause.message}`;
    resetting.value = false;
  }
}

export function useSession() {
  return {
    session,
    demoUsers,
    selectedUser,
    selectedProfile,
    resetting,
    loadDemoUsers,
    authenticate,
    connectRealtime,
    disconnectRealtime,
    resetSystem,
  };
}
