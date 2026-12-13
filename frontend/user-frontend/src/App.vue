<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from "vue";

import AlertStack from "./components/layout/AlertStack.vue";
import GameMenu from "./components/layout/GameMenu.vue";
import HudBar from "./components/layout/HudBar.vue";
import { useRoute } from "./composables/useRoute";
import { loadPage } from "./composables/usePageLoader";
import { useChat } from "./stores/chat";
import { useOrders } from "./stores/orders";
import { useSession } from "./stores/session";
import { useUi } from "./stores/ui";
import ChatView from "./views/ChatView.vue";
import HistoryView from "./views/HistoryView.vue";
import MallView from "./views/MallView.vue";
import OrderDetailView from "./views/OrderDetailView.vue";
import ProfileView from "./views/ProfileView.vue";

const { route, path, navigate, start, stop } = useRoute();
const {
  session,
  demoUsers,
  selectedUser,
  resetting,
  loadDemoUsers,
  authenticate,
  connectRealtime,
  disconnectRealtime,
  resetSystem,
} = useSession();
const { error, notice, loading } = useUi();
const { order } = useOrders();
const { chatState, handleRealtimeEvent, updateAiProcessing } = useChat();

const isChat = computed(() => path.value === "/chat" || path.value === "/");
const stage = computed(() => {
  if (path.value === "/mall")
    return { no: "STAGE 01", code: "ITEM SHOP", title: "道具商店" };
  if (isChat.value)
    return { no: "STAGE 02", code: "COMM LINK", title: "通讯终端" };
  if (path.value === "/history")
    return { no: "STAGE 03", code: "SAVE DATA", title: "存档记录" };
  if (path.value === "/me")
    return { no: "STAGE 04", code: "PLAYER", title: "角色面板" };
  return { no: "STAGE 04-B", code: "QUEST", title: "任务详情" };
});

async function establishSession() {
  error.value = "";
  loading.value = true;
  updateAiProcessing();
  try {
    await authenticate();
    connectRealtime({
      onState: (state) => {
        chatState.value = state;
      },
      onEvent: handleRealtimeEvent,
    });
    await loadPage();
  } catch (cause) {
    error.value = cause.message;
  } finally {
    loading.value = false;
  }
}

function selectAccount(value) {
  selectedUser.value = value;
  establishSession();
}

onMounted(async () => {
  start();
  await loadDemoUsers();
  await establishSession();
});
onBeforeUnmount(() => {
  stop();
  disconnectRealtime();
});
watch(route, () => loadPage());
</script>

<template>
  <div class="arcade">
    <div class="crt-overlay" aria-hidden="true"></div>
    <GameMenu
      :path="path"
      :demo-users="demoUsers"
      :selected-user="selectedUser"
      :token="session.token"
      :resetting="resetting"
      @navigate="navigate"
      @reset="resetSystem"
      @select-account="selectAccount"
    />

    <div class="screen">
      <HudBar
        :stage="stage"
        :player-name="session.user?.display_name"
        :chat-state="chatState"
        :loading="loading"
      />
      <main :class="['stage', { 'chat-stage': isChat }]">
        <AlertStack
          :error="error"
          :notice="notice"
          @dismiss-error="error = ''"
          @dismiss-notice="notice = ''"
        />

        <MallView v-if="path === '/mall'" />
        <ChatView v-else-if="isChat" />
        <HistoryView v-else-if="path === '/history'" />
        <ProfileView v-else-if="path === '/me'" />
        <OrderDetailView v-else-if="order" />
      </main>
    </div>
  </div>
</template>
