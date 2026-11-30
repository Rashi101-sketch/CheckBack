import { useEffect, useRef, useState } from "react";
import { operatorKey } from "./api";

/**
 * Subscribe to live updates for one view. Uses the WebSocket at /ws and falls back to polling
 * `fallback` every 1.5 s while the socket is down, so the screen never freezes.
 */
export function useLive<T>(view: "console" | "pendant" | "family", id = "", fallback?: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fallbackRef = useRef(fallback);
  fallbackRef.current = fallback;

  useEffect(() => {
    let socket: WebSocket | null = null;
    let closed = false;
    let retry: number | undefined;
    let poll: number | undefined;

    const startPolling = () => {
      if (poll || !fallbackRef.current) return;
      const tick = () =>
        fallbackRef.current?.().then((d) => { setData(d); setError(null); }).catch((e: Error) => setError(e.message));
      tick();
      poll = window.setInterval(tick, 1500);
    };
    const stopPolling = () => {
      if (poll) window.clearInterval(poll);
      poll = undefined;
    };

    const open = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const params = new URLSearchParams({ view });
      if (id) params.set("id", id);
      const key = operatorKey();
      if (key) params.set("key", key);
      socket = new WebSocket(`${proto}://${location.host}/ws?${params}`);
      socket.onopen = () => { setConnected(true); setError(null); stopPolling(); };
      socket.onmessage = (e) => {
        try {
          setData(JSON.parse(e.data) as T);
        } catch {
          /* ignore a malformed frame */
        }
      };
      socket.onclose = () => {
        setConnected(false);
        if (closed) return;
        startPolling();
        retry = window.setTimeout(open, 2000);
      };
      socket.onerror = () => socket?.close();
    };
    // First paint over plain HTTP, so a slow socket (venue Wi-Fi, proxies) never leaves a blank screen.
    fallbackRef.current?.().then((d) => { if (!closed) setData((cur) => cur ?? d); }).catch(() => undefined);
    open();
    return () => {
      closed = true;
      window.clearTimeout(retry);
      stopPolling();
      socket?.close();
    };
  }, [view, id]);

  return { data, connected, error };
}
