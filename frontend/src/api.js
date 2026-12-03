// API client. All backend calls live here — components never build URLs or headers.
//
// API base: empty in production (same-origin via the nginx gateway), or http://localhost:8000
// when running frontend dev server locally.
const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const TOKEN_KEY = "shrink_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
const saveToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

// After "Login with GitHub" the server redirects to /#token=... or /#error=...
// Store the token and clear the fragment from the address bar.
export function acceptTokenFromHash() {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const token = params.get("token");
  const error = params.get("error");
  if (token) saveToken(token);
  if (token || error) window.history.replaceState(null, "", window.location.pathname + window.location.search);
  return error ? "GitHub sign-in failed. Please try again." : "";
}

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth && getToken()) headers.Authorization = `Bearer ${getToken()}`;

  const res = await fetch(`${API}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = res.status === 204 ? null : await res.json().catch(() => null);

  if (res.status === 401 && auth) {
    saveToken(null);
    window.dispatchEvent(new Event("auth-expired"));
  }
  if (!res.ok) {
    const err = new Error(typeof data?.detail === "string" ? data.detail : "Something went wrong. Please try again.");
    err.status = res.status;
    err.detail = data?.detail;
    throw err;
  }
  return data;
}

async function authenticate(path, username, password) {
  try {
    const data = await request(path, { method: "POST", body: { username, password }, auth: false });
    saveToken(data.access_token);
  } catch (err) {
    if (err.status === 422)
      throw new Error("Username: 3–30 letters, numbers or underscores. Password: at least 8 characters.");
    throw err;
  }
}

// ---- auth
export const login = (u, p) => authenticate("/api/v1/auth/login", u, p);
export const register = (u, p) => authenticate("/api/v1/auth/register", u, p);
export const logout = () => saveToken(null);
export const getMe = () => request("/api/v1/auth/me");
export const getProviders = () => request("/api/v1/auth/providers", { auth: false });
export const githubLoginUrl = `${API}/api/v1/auth/github/login`;

// ---- links
export const listLinks = () => request("/api/v1/links");
export const getStats = (code) => request(`/api/v1/stats/${code}`);
export const getAnalytics = (code, days) => request(`/api/v1/stats/${code}/analytics?days=${days}`);
export const deleteLink = (code) => request(`/api/v1/links/${code}`, { method: "DELETE" });

export async function shorten(url) {
  try {
    return await request("/api/v1/shorten", { method: "POST", body: { url } });
  } catch (err) {
    if (err.status === 422) {
      const prefix = "Value error, ";
      const msg = Array.isArray(err.detail) ? err.detail[0]?.msg : "";
      if (msg?.startsWith(prefix)) throw new Error(msg.slice(prefix.length));
      throw new Error("That doesn't look like a valid link. Start with http:// or https://");
    }
    throw err;
  }
}

// ---- admin
export const adminUsers = () => request("/api/v1/admin/users");
export const adminAudit = (action) =>
  request(`/api/v1/admin/audit-logs?limit=50${action ? `&action=${encodeURIComponent(action)}` : ""}`);
export const adminSetLink = (code, enabled) =>
  request(`/api/v1/admin/links/${encodeURIComponent(code)}/${enabled ? "enable" : "disable"}`, { method: "POST" });

// ---- realtime
export function openLiveSocket(code) {
  const base = (API || window.location.origin).replace(/^http/, "ws");
  return new WebSocket(`${base}/api/v1/ws/links/${code}`);
}
