// Live-click WebSocket check. Needs Node 22+ (built-in WebSocket).
//   node postman/ws-live-test.mjs <baseUrl> <token> <code>
// Then open the short link in a browser and watch the "click" messages arrive.
const [, , base = "http://localhost:8000", token, code] = process.argv;

if (!token || !code) {
  console.error("Usage: node ws-live-test.mjs <baseUrl> <token> <code>");
  process.exit(1);
}

const url = base.replace(/^http/, "ws") + `/api/v1/ws/links/${code}`;
console.log("Connecting to", url);
const socket = new WebSocket(url);

// The token goes in the first message, never in the URL (URLs end up in logs)
socket.onopen = () => socket.send(JSON.stringify({ token }));
socket.onmessage = (event) => console.log(new Date().toISOString(), event.data);
socket.onerror = () => console.error("Connection error: is the API running?");
socket.onclose = (event) => {
  const reason = { 4401: "not authenticated", 4404: "not your link", 1011: "server problem (is Redis up?)" }[event.code] || "";
  console.log(`Closed with code ${event.code} ${reason}`);
  process.exit(0);
};

setTimeout(() => { console.log("Stopping after 2 minutes."); socket.close(); }, 120_000);
