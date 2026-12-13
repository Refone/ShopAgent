import { CUSTOMER_SERVICE_URL, toWebSocketBase } from "./client";

export function createRealtimeConnection(token, callbacks = {}) {
  let socket;
  let stopped = false;
  let retryTimer;
  let attempts = 0;
  let hasConnected = false;
  const websocketUrl = `${toWebSocketBase(CUSTOMER_SERVICE_URL)}/api/v1/realtime`;

  const clearTimers = () => {
    window.clearTimeout(retryTimer);
  };
  const connect = () => {
    if (stopped) return;
    callbacks.onState?.(attempts ? "reconnecting" : "connecting");
    socket = new WebSocket(websocketUrl);
    socket.addEventListener("open", () =>
      socket.send(JSON.stringify({ type: "authenticate", token })),
    );
    socket.addEventListener("message", (browserEvent) => {
      const event = JSON.parse(browserEvent.data);
      if (event.event_type === "connected") {
        const reconnected = hasConnected;
        hasConnected = true;
        attempts = 0;
        callbacks.onState?.("connected");
        callbacks.onConnected?.({ reconnected });
      } else {
        callbacks.onEvent?.(event);
      }
    });
    socket.addEventListener("close", () => {
      clearTimers();
      if (stopped) return callbacks.onState?.("closed");
      callbacks.onState?.("reconnecting");
      retryTimer = window.setTimeout(
        connect,
        Math.min(1000 * 2 ** attempts++, 10000),
      );
    });
    socket.addEventListener("error", () => socket?.close());
  };
  connect();
  return {
    close() {
      stopped = true;
      clearTimers();
      socket?.close(1000, "client closed");
    },
  };
}
