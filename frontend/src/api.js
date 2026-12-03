// API client. All backend calls live here — components never build URLs or headers.
//
// Empty uses same-origin in production and the Vite API proxy during local development.
const API = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");
const TOKEN_KEY = "shrink_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
const saveToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

function getErrorMessage(data, status) {
  const detail = data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "";
        return [field, item.msg].filter(Boolean).join(": ");
      })
      .filter(Boolean);
    if (messages.length) return messages.join(" ");
  }
  return `Request failed (${status}). Please try again.`;
}

// After "Login with GitHub" the server redirects to /#token=... or /#error=...
// Store the token and clear the fragment from the address bar.
export function acceptTokenFromHash() {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const token = params.get("token");
  const error = params.get("error");
  if (token) saveToken(token);
  if (token || error) window.history.replaceState(null, "", window.location.pathname + window.location.search);
  if (error === "invalid_state") return "GitHub sign-in expired. Please try again.";
  if (error === "github_failed") return "GitHub sign-in could not be completed. Please try again.";
  return error ? "GitHub sign-in failed. Please try again." : "";
}

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};
  const token = auth ? getToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let res;
  try {
    res = await fetch(`${API}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Unable to reach the server. Check your connection and try again.");
  }

  let data = null;
  if (res.status !== 204) {
    const text = await res.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = { detail: text };
      }
    }
  }

  if (res.status === 401 && auth) {
    saveToken(null);
    window.dispatchEvent(new Event("auth-expired"));
  }
  if (!res.ok) {
    const message = getErrorMessage(data, res.status);
    const requestId = data?.request_id;
    const err = new Error(requestId ? `${message} (Request ID: ${requestId})` : message);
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
    if (err.status === 422) {
      throw new Error("Use a username of 3–30 letters, numbers, or underscores and a password of 8–128 characters.");
    }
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
export const listLinks = (limit = 50, offset = 0) =>
  request(`/api/v1/links?limit=${limit}&offset=${offset}`);
export const getStats = (code) => request(`/api/v1/stats/${encodeURIComponent(code)}`);
export const getAnalytics = (code, days) =>
  request(`/api/v1/stats/${encodeURIComponent(code)}/analytics?days=${days}`);
export const deleteLink = (code) =>
  request(`/api/v1/links/${encodeURIComponent(code)}`, { method: "DELETE" });
export const assistantChat = (body) =>
  request("/api/v1/assistant/chat", { method: "POST", body });

export async function shorten(url) {
  try {
    return await request("/api/v1/shorten", { method: "POST", body: { url } });
  } catch (err) {
    if (err.status === 422) {
      const issue = Array.isArray(err.detail) ? err.detail[0]?.msg : err.detail;
      if (typeof issue === "string") {
        throw new Error(issue.replace(/^Value error,\s*/, ""));
      }
      throw new Error("Enter a valid URL that starts with http:// or https://.");
    }
    throw err;
  }
}

// ---- admin
export const adminUsers = (limit = 50, offset = 0) =>
  request(`/api/v1/admin/users?limit=${limit}&offset=${offset}`);
export const adminAudit = ({ action = "", limit = 50, offset = 0 } = {}) => {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (action) params.set("action", action);
  return request(`/api/v1/admin/audit-logs?${params}`);
};
export const adminSetLink = (code, enabled) =>
  request(`/api/v1/admin/links/${encodeURIComponent(code)}/${enabled ? "enable" : "disable"}`, { method: "POST" });

// ---- realtime
export function openLiveSocket(code) {
  const url = new URL(API || window.location.origin, window.location.origin);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = `/api/v1/ws/links/${encodeURIComponent(code)}`;
  url.search = "";
  url.hash = "";
  return new WebSocket(url);
}
