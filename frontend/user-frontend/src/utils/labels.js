export function conversationModeLabel(mode) {
  return (
    {
      AI: "AI 客服",
      BOT: "AI 客服",
      QUEUED: "等待人工",
      HUMAN: "人工服务中",
      CLOSED: "已结束",
    }[mode] || mode
  );
}

export function afterSaleKind(kind) {
  return (
    { refund: "仅退款", return: "退货退款", exchange: "换货" }[kind] || kind
  );
}

export function afterSaleStatus(status) {
  return (
    {
      pending: "待处理",
      approved: "已通过",
      processing: "处理中",
      completed: "已完成",
      rejected: "未通过",
    }[status] || status
  );
}

export function logisticsStatus(status) {
  return (
    {
      pending: "待揽收",
      picked_up: "已揽收",
      in_transit: "运输中",
      delivered: "已签收",
      exception: "物流异常",
    }[status] || status
  );
}
