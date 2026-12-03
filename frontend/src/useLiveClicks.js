import { useEffect, useRef, useState } from "react";
import { getToken, openLiveSocket } from "./api";

/** Opens a WebSocket for one link and calls onClick for every click as it happens.
 *  Returns "connecting" | "live" | "offline". Reconnects automatically if the
 *  connection drops, but gives up on auth errors (close codes 4401/4404). */
export function useLiveClicks(code, onClick) {
  const [status, setStatus] = useState("connecting");
  const handler = useRef(onClick);
  handler.current = onClick; // always call the latest callback without reconnecting

  useEffect(() => {
    let closedByUs = false;
    let retryTimer;
    let socket;

    function connect() {
      setStatus("connecting");
      try {
        socket = openLiveSocket(code);
      } catch {
        setStatus("offline");
        retryTimer = setTimeout(connect, 5000);
        return;
      }

      socket.onopen = () => socket.send(JSON.stringify({ token: getToken() }));
      socket.onmessage = (event) => {
        let message;
        try {
          message = JSON.parse(event.data);
        } catch {
          setStatus("offline");
          socket.close(1011, "Invalid server message");
          return;
        }

        if (!message || typeof message !== "object" || typeof message.type !== "string") {
          setStatus("offline");
          socket.close(1011, "Invalid server message");
        } else if (message.type === "ready") setStatus("live");
        else if (message.type === "click") handler.current(message);
        else if (message.type === "error") setStatus("offline");
      };
      socket.onerror = () => setStatus("offline");
      socket.onclose = (event) => {
        if (closedByUs) return;
        setStatus("offline");
        if (event.code < 4400) retryTimer = setTimeout(connect, 5000);
      };
    }

    connect();
    return () => {
      closedByUs = true;
      clearTimeout(retryTimer);
      socket?.close();
    };
  }, [code]);

  return status;
}
