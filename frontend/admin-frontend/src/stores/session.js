import { computed, reactive, ref } from "vue";

import { adminApi, login } from "../api";
import { useUi } from "./ui";

const account = ref(localStorage.getItem("staff_id") || "admin_001");
const session = reactive({ token: "", principal: null, name: "" });
const isAdmin = computed(() => account.value.startsWith("admin_"));
const resetting = ref(false);

async function authenticate() {
  const result = await login(account.value);
  session.token = result.access_token;
  session.principal = result.principal;
  session.name = result.display_name;
}

async function resetSystem() {
  const { error, notice } = useUi();
  if (!session.token || resetting.value) return;
  if (!confirm("确认重置系统？所有演示数据将恢复到初始状态。")) return;
  resetting.value = true;
  error.value = "";
  try {
    await adminApi.resetSystem(session.token);
    notice.value = "系统已重置，正在刷新…";
    setTimeout(() => window.location.reload(), 600);
  } catch (cause) {
    error.value = `重置失败：${cause.message}`;
    resetting.value = false;
  }
}

export function useSession() {
  return {
    account,
    session,
    isAdmin,
    resetting,
    authenticate,
    resetSystem,
  };
}
