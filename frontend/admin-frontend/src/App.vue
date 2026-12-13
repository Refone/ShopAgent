<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";

import { createRealtimeConnection } from "./api";
import AlertStack from "./components/layout/AlertStack.vue";
import ConsoleSidebar from "./components/layout/ConsoleSidebar.vue";
import ConsoleStatusBar from "./components/layout/ConsoleStatusBar.vue";
import { useHandoffs } from "./stores/handoffs";
import { useKnowledge } from "./stores/knowledge";
import { useObservability } from "./stores/observability";
import { useSession } from "./stores/session";
import { useUi } from "./stores/ui";
import HandoffsView from "./views/HandoffsView.vue";
import KnowledgeView from "./views/KnowledgeView.vue";
import ObservabilityView from "./views/ObservabilityView.vue";

const section = ref("handoffs");
const { account, session, isAdmin, resetting, authenticate, resetSystem } =
  useSession();
const { error, notice, execute } = useUi();
const { loadHandoffs } = useHandoffs();
const { loadKnowledge } = useKnowledge();
const { loadObservability, resetSelectedRun } = useObservability();
let realtime;

async function loadSection() {
  resetSelectedRun();
  if (section.value === "handoffs") await loadHandoffs();
  if (section.value === "observability") await loadObservability(isAdmin.value);
  if (section.value === "knowledge") await loadKnowledge();
}

async function authenticateAccount() {
  section.value = isAdmin.value ? "observability" : "handoffs";
  localStorage.setItem("staff_id", account.value);
  await execute(async () => {
    await authenticate();
    realtime?.close();
    realtime = null;
    if (!isAdmin.value) {
      let hasConnected = false;
      realtime = createRealtimeConnection(session.token, {
        onState: (state) => {
          if (state !== "connected") return;
          if (hasConnected)
            loadHandoffs().catch((cause) => {
              error.value = cause.message;
            });
          hasConnected = true;
        },
        onEvent: () => {
          if (section.value === "handoffs") {
            loadHandoffs().catch((cause) => {
              error.value = cause.message;
            });
          }
        },
      });
    }
    await loadSection();
  });
}

function selectSection(next) {
  section.value = next;
  loadSection();
}

function selectAccount(value) {
  account.value = value;
  authenticateAccount();
}

onMounted(authenticateAccount);
onBeforeUnmount(() => realtime?.close());
</script>

<template>
  <div class="console">
    <div class="crt-overlay" aria-hidden="true"></div>
    <ConsoleSidebar
      :account="account"
      :is-admin="isAdmin"
      :section="section"
      :role="session.principal?.role || 'loading'"
      :token="session.token"
      :resetting="resetting"
      @reset="resetSystem"
      @select-section="selectSection"
      @select-account="selectAccount"
    />

    <div class="console-screen">
      <ConsoleStatusBar :section="section" :name="session.name" />
      <main class="console-main">
        <AlertStack
          :error="error"
          :notice="notice"
          @dismiss-error="error = ''"
          @dismiss-notice="notice = ''"
        />

        <HandoffsView v-if="section === 'handoffs'" />
        <KnowledgeView v-else-if="section === 'knowledge'" />
        <ObservabilityView v-else />
      </main>
    </div>
  </div>
</template>
