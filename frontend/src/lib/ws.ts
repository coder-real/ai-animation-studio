import { getWsUrl } from "./api";
import type { WsMessage } from "./types";

/** Live activity feed with automatic reconnect + backoff. */
export function subscribeActivity(onMessage: (message: WsMessage) => void): () => void {
  let closed = false;
  let socket: WebSocket | null = null;
  let retry = 0;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const connect = () => {
    if (closed) return;
    socket = new WebSocket(getWsUrl());
    socket.onopen = () => {
      retry = 0;
    };
    socket.onmessage = (event) => {
      try {
        onMessage(JSON.parse(String(event.data)) as WsMessage);
      } catch {
        /* ignore malformed frames */
      }
    };
    socket.onclose = () => {
      if (closed) return;
      retry = Math.min(retry + 1, 6);
      timer = setTimeout(connect, 500 * 2 ** retry);
    };
    socket.onerror = () => socket?.close();
  };

  connect();
  return () => {
    closed = true;
    if (timer) clearTimeout(timer);
    socket?.close();
  };
}
