<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from "vue";

import AlertStack from "./components/layout/AlertStack.vue";
import AppHeader from "./components/layout/AppHeader.vue";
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
  <div class="app-shell">
    <AppHeader
      :path="path"
      :demo-users="demoUsers"
      :selected-user="selectedUser"
      :token="session.token"
      :resetting="resetting"
      @navigate="navigate"
      @reset="resetSystem"
      @select-account="selectAccount"
    />

    <main :class="['page', { 'chat-page': isChat }]">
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
</template>
