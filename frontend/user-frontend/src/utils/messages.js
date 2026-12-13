import DOMPurify from "dompurify";
import { marked } from "marked";

marked.setOptions({ gfm: true, breaks: true });

// Extract a plain-text preview from any supported message content shape.
export function messageText(message) {
  const content = message.content || {};
  if (content.text) return content.text;
  if (Array.isArray(content.blocks))
    return content.blocks.map((block) => block.content).join("\n\n");
  if (content.object_type === "order") return `已发送订单 ${content.object_id}`;
  if (content.object_type === "product")
    return `已发送商品 ${content.object_id}`;
  return "暂不支持的消息";
}

export function messageHtml(message) {
  return DOMPurify.sanitize(marked.parse(messageText(message)), {
    USE_PROFILES: { html: true },
  });
}

export function actionHref(message) {
  return message.content?.page_action?.href;
}

// Only object choices with a complete payload are actionable.
export function messageChoices(message) {
  const choices = message.content?.choices;
  if (!Array.isArray(choices)) return [];
  return choices.filter(
    (choice) =>
      ["order", "product"].includes(choice?.object_type) &&
      typeof choice?.object_id === "string" &&
      typeof choice?.label === "string",
  );
}
