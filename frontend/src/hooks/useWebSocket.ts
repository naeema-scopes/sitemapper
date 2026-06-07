import { useCallback, useEffect, useRef, useState } from "react";
import { getToken } from "../api/client";
import type { WebSocketMessage } from "../types";

interface WebSocketState {
  status: string;
  pagesFound: number;
  currentUrl: string;
  connected: boolean;
  error: string | null;
}

const WS_BASE_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000";

export function useWebSocket(jobId: string | undefined): WebSocketState {
  const [state, setState] = useState<WebSocketState>({
    status: "pending",
    pagesFound: 0,
    currentUrl: "",
    connected: false,
    error: null,
  });

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 10;
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout>>();

  const connect = useCallback(() => {
    if (!jobId) return;

    const token = getToken();
    if (!token) {
      setState((prev) => ({ ...prev, error: "Not authenticated" }));
      return;
    }

    const ws = new WebSocket(`${WS_BASE_URL}/ws/crawl/${jobId}?token=${token}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setState((prev) => ({ ...prev, connected: true, error: null }));
      reconnectAttempts.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const data: WebSocketMessage = JSON.parse(event.data);

        if (data.type === "heartbeat") return;

        if (data.type === "error") {
          setState((prev) => ({
            ...prev,
            error: data.message || "Unknown error",
          }));
          return;
        }

        setState((prev) => ({
          ...prev,
          status: data.status || prev.status,
          pagesFound: data.pages_found ?? prev.pagesFound,
          currentUrl: data.current_url || prev.currentUrl,
          error: null,
        }));
      } catch {
        // Ignore parse errors
      }
    };

    ws.onclose = (event) => {
      setState((prev) => ({ ...prev, connected: false }));
      wsRef.current = null;

      // Don't reconnect on normal close or auth failure
      if (event.code === 1000 || event.code === 4001) return;

      // Reconnect with exponential backoff and jitter
      if (reconnectAttempts.current < maxReconnectAttempts) {
        const baseDelay = Math.min(
          1000 * Math.pow(2, reconnectAttempts.current),
          30000
        );
        const jitter = Math.random() * 1000;
        const delay = baseDelay + jitter;

        reconnectAttempts.current += 1;
        reconnectTimeoutRef.current = setTimeout(connect, delay);
      }
    };

    ws.onerror = () => {
      setState((prev) => ({
        ...prev,
        error: "WebSocket connection error",
      }));
    };
  }, [jobId]);

  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close(1000);
        wsRef.current = null;
      }
    };
  }, [connect]);

  return state;
}
