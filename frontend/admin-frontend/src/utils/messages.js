// Extract a plain-text preview from any supported message content shape.
export function messageText(message) {
  const content = message.content || {};
  return (
    content.text ||
    content.blocks?.map((item) => item.content).join("\n\n") ||
    "对象消息"
  );
}

export function isSystemNotice(message) {
  if (message.role !== "HUMAN") return false;
  const text = messageText(message);
  return (
    text.includes("已经接入") ||
    text.includes("已接入") ||
    text.includes("由 AI")
  );
}
