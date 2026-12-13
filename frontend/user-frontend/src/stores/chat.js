import { computed, nextTick, ref } from "vue";

import { customerApi, newId } from "../api";
import { useRoute } from "../composables/useRoute";
import { conversationModeLabel } from "../utils/labels";
import { messageText } from "../utils/messages";
import { useOrders } from "./orders";
import { useSession } from "./session";
import { useUi } from "./ui";

const messages = ref([]);
const historyMessages = ref([]);
const expandedConversationIds = ref(new Set());
const conversationUuid = ref(null);
const conversationMode = ref("BOT");
const draft = ref("");
const chatState = ref("closed");
const aiProcessingState = ref("idle");
const aiProcessingMessage = ref("");
const choiceSending = ref(false);
const pendingConsult = ref(null);
const messageList = ref(null);

const { path, navigate } = useRoute();
const serviceLabel = computed(() =>
  conversationModeLabel(conversationMode.value),
);
const historyGroups = computed(() => {
  const groups = new Map();
  for (const message of historyMessages.value) {
    if (!groups.has(message.conversation_uuid)) {
      groups.set(message.conversation_uuid, {
        id: message.conversation_uuid,
        messages: [],
      });
    }
    groups.get(message.conversation_uuid).messages.push(message);
  }
  return [...groups.values()]
    .map((group) => ({
      ...group,
      title: messageText(group.messages[0]),
      preview: messageText(group.messages[group.messages.length - 1]),
    }))
    .reverse();
});

function scrollToBottom(behavior = "smooth") {
  nextTick(() =>
    messageList.value?.scrollTo({
      top: messageList.value.scrollHeight,
      behavior,
    }),
  );
}

function toggleHistoryGroup(conversationUuidToToggle) {
  const next = new Set(expandedConversationIds.value);
  if (next.has(conversationUuidToToggle)) next.delete(conversationUuidToToggle);
  else next.add(conversationUuidToToggle);
  expandedConversationIds.value = next;
}

function appendMessage(message) {
  messages.value.push(message);
  scrollToBottom();
}

function updateAiProcessing(state = "idle", message = "") {
  aiProcessingState.value = state;
  aiProcessingMessage.value = message;
  scrollToBottom();
}

async function loadHistory() {
  const { session } = useSession();
  if (!session.token) return;
  const data = await customerApi.history(session.token);
  conversationUuid.value = data.conversation_uuid;
  conversationMode.value = data.conversation_mode;
  historyMessages.value = data.messages;
  messages.value = data.messages.filter(
    (message) => message.conversation_uuid === conversationUuid.value,
  );
  if (!expandedConversationIds.value.size && conversationUuid.value) {
    expandedConversationIds.value = new Set([conversationUuid.value]);
  }
  await nextTick();
  messageList.value?.scrollTo({ top: messageList.value.scrollHeight });
}

async function loadChat() {
  const { loadOrders } = useOrders();
  const [historyResult, orderResult] = await Promise.allSettled([
    loadHistory(),
    loadOrders(),
  ]);

  const { error } = useUi();
  const failures = [];
  if (historyResult.status === "rejected") {
    failures.push(
      `聊天记录加载失败：${historyResult.reason?.message || "未知错误"}`,
    );
  }
  if (orderResult.status === "rejected") {
    failures.push(`订单加载失败：${orderResult.reason?.message || "未知错误"}`);
  }
  if (failures.length) error.value = failures.join("；");
}

function handleRealtimeEvent(message) {
  if (!message || !message.content) return;
  if (message.conversation_mode) {
    conversationMode.value = message.conversation_mode;
  }
  appendMessage(message);
  if (path.value === "/history") {
    loadHistory().catch((cause) => {
      useUi().error.value = `历史会话刷新失败：${cause.message}`;
    });
  }
  if (message.role === "AI" && message.content?.kind === "error") {
    updateAiProcessing("failed", messageText(message));
  } else {
    updateAiProcessing();
  }
}

async function sendPayload(type, content) {
  const { session } = useSession();
  const { error } = useUi();
  if (conversationMode.value === "AI") {
    updateAiProcessing("active", "AI 正在处理你的问题");
  } else {
    updateAiProcessing();
  }
  const optimistic = {
    message_uuid: newId("msg"),
    role: "USER",
    type,
    content,
    delivery_status: "sending",
  };
  appendMessage(optimistic);
  try {
    await customerApi.send(session.token, {
      message_uuid: optimistic.message_uuid,
      type,
      content,
    });
    const current = messages.value.find(
      (item) => item.message_uuid === optimistic.message_uuid,
    );
    if (current?.delivery_status === "sending")
      current.delivery_status = "sent";
  } catch (cause) {
    updateAiProcessing();
    const current = messages.value.find(
      (item) => item.message_uuid === optimistic.message_uuid,
    );
    if (current?.delivery_status === "sending")
      current.delivery_status = "failed";
    error.value = cause.message;
  }
}

async function sendMessage() {
  const { loading } = useUi();
  const text = draft.value.trim();
  if (!text || loading.value) return;
  draft.value = "";
  await sendPayload("text", { text });
}

function consultObject(objectType, objectId) {
  pendingConsult.value = { objectType, objectId };
  navigate("/chat");
}

async function selectChoice(choice) {
  if (choiceSending.value) return;
  choiceSending.value = true;
  try {
    const content = {
      object_type: choice.object_type,
      object_id: choice.object_id,
    };
    if (typeof choice.query_text === "string") {
      content.query_text = choice.query_text;
    }
    await sendPayload("object", content);
  } finally {
    choiceSending.value = false;
  }
}

export function useChat() {
  return {
    messages,
    historyMessages,
    expandedConversationIds,
    conversationUuid,
    conversationMode,
    draft,
    chatState,
    aiProcessingState,
    aiProcessingMessage,
    choiceSending,
    pendingConsult,
    messageList,
    serviceLabel,
    historyGroups,
    toggleHistoryGroup,
    appendMessage,
    updateAiProcessing,
    handleRealtimeEvent,
    loadHistory,
    loadChat,
    sendPayload,
    sendMessage,
    consultObject,
    selectChoice,
  };
}
