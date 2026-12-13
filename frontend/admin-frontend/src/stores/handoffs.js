import { computed, nextTick, ref } from "vue";

import { adminApi } from "../api";
import { useSession } from "./session";
import { useUi } from "./ui";

const handoffs = ref([]);
const selectedHandoff = ref(null);
const conversation = ref(null);
const transcriptRef = ref(null);
const reply = ref("");
const accepting = ref(false);

const { session } = useSession();
const canManageSelectedHandoff = computed(
  () =>
    selectedHandoff.value?.status === "ACTIVE" &&
    selectedHandoff.value.staff_id === session.principal?.user_id,
);

function scrollToBottom() {
  nextTick(() =>
    transcriptRef.value?.scrollTo({
      top: transcriptRef.value.scrollHeight,
      behavior: "smooth",
    }),
  );
}

async function loadHandoffs() {
  handoffs.value = await adminApi.handoffs(session.token);
  if (selectedHandoff.value) {
    selectedHandoff.value =
      handoffs.value.find((item) => item.id === selectedHandoff.value.id) ||
      null;
    if (selectedHandoff.value) await openHandoff(selectedHandoff.value);
  }
}

async function openHandoff(item) {
  selectedHandoff.value = item;
  conversation.value = await adminApi.messages(session.token, item.id);
  scrollToBottom();
}

async function acceptHandoff() {
  const { error, notice } = useUi();
  accepting.value = true;
  error.value = "";
  try {
    await adminApi.accept(session.token, selectedHandoff.value.id);
    notice.value = "会话已接入";
    await loadHandoffs();
  } catch (cause) {
    if (cause.status === 409) {
      const handoffId = selectedHandoff.value?.id;
      await loadHandoffs();
      const handoff = handoffs.value.find((item) => item.id === handoffId);
      notice.value = handoff?.staff_id
        ? `该工单已被客服 ${handoff.staff_id} 接入`
        : "该工单已被其他客服接入";
    } else {
      error.value = cause.message;
    }
  } finally {
    accepting.value = false;
  }
}

async function sendReply() {
  const { execute } = useUi();
  const text = reply.value.trim();
  if (!text) return;
  await execute(async () => {
    await adminApi.reply(session.token, selectedHandoff.value.id, text);
    reply.value = "";
    conversation.value.messages.push({ role: "HUMAN", content: { text } });
    scrollToBottom();
  });
}

async function resolveHandoff() {
  const { execute, notice } = useUi();
  if (!confirm("确认结束人工服务并交还 AI 客服？")) return;
  await execute(async () => {
    await adminApi.resolve(session.token, selectedHandoff.value.id);
    selectedHandoff.value = null;
    conversation.value = null;
    notice.value = "人工服务已结束";
    await loadHandoffs();
  });
}

export function useHandoffs() {
  return {
    handoffs,
    selectedHandoff,
    conversation,
    transcriptRef,
    reply,
    accepting,
    canManageSelectedHandoff,
    loadHandoffs,
    openHandoff,
    acceptHandoff,
    sendReply,
    resolveHandoff,
  };
}
