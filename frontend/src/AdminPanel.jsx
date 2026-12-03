import { useEffect, useRef, useState } from "react";
import { adminAudit, adminSetLink, adminUsers } from "./api";

const PAGE_SIZE = 50;

function formatDate(value) {
  const normalized = /(?:Z|[+-]\d{2}:\d{2})$/i.test(value) ? value : `${value}Z`;
  const date = new Date(normalized);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export default function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [usersLoading, setUsersLoading] = useState(true);
  const [usersMoreLoading, setUsersMoreLoading] = useState(false);
  const [usersHasMore, setUsersHasMore] = useState(false);
  const [logs, setLogs] = useState([]);
  const [logsLoading, setLogsLoading] = useState(true);
  const [logsMoreLoading, setLogsMoreLoading] = useState(false);
  const [logsHasMore, setLogsHasMore] = useState(false);
  const [actionInput, setActionInput] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [code, setCode] = useState("");
  const [moderating, setModerating] = useState(false);
  const [message, setMessage] = useState("");
  const [usersError, setUsersError] = useState("");
  const [logsError, setLogsError] = useState("");
  const [moderationError, setModerationError] = useState("");
  const usersRequest = useRef(0);
  const logsRequest = useRef(0);

  async function loadUsers(offset = 0, append = false) {
    const requestId = ++usersRequest.current;
    if (append) setUsersMoreLoading(true);
    else {
      setUsersLoading(true);
      setUsersError("");
    }

    try {
      const page = await adminUsers(PAGE_SIZE, offset);
      if (requestId !== usersRequest.current) return;
      setUsers((current) => {
        if (!append) return page;
        const existing = new Set(current.map((user) => user.id));
        return [...current, ...page.filter((user) => !existing.has(user.id))];
      });
      setUsersHasMore(page.length === PAGE_SIZE);
    } catch (requestError) {
      if (requestId === usersRequest.current) setUsersError(requestError.message);
    } finally {
      if (requestId === usersRequest.current) {
        setUsersLoading(false);
        setUsersMoreLoading(false);
      }
    }
  }

  async function loadLogs(action = actionFilter, offset = 0, append = false) {
    const requestId = ++logsRequest.current;
    if (append) setLogsMoreLoading(true);
    else {
      setLogsLoading(true);
      setLogsError("");
    }

    try {
      const page = await adminAudit({ action, limit: PAGE_SIZE, offset });
      if (requestId !== logsRequest.current) return;
      setLogs((current) => {
        if (!append) return page;
        const existing = new Set(current.map((log) => log.id));
        return [...current, ...page.filter((log) => !existing.has(log.id))];
      });
      setLogsHasMore(page.length === PAGE_SIZE);
    } catch (requestError) {
      if (requestId === logsRequest.current) setLogsError(requestError.message);
    } finally {
      if (requestId === logsRequest.current) {
        setLogsLoading(false);
        setLogsMoreLoading(false);
      }
    }
  }

  useEffect(() => {
    loadUsers();
    loadLogs("");
  }, []);

  async function moderate(enabled) {
    const shortCode = code.trim();
    if (!shortCode) return;

    setModerationError("");
    setMessage("");
    setModerating(true);
    try {
      const link = await adminSetLink(shortCode, enabled);
      setMessage(`${link.short_code} is now ${link.is_active ? "enabled" : "disabled"}.`);
      await loadLogs(actionFilter);
    } catch (requestError) {
      setModerationError(requestError.message);
    } finally {
      setModerating(false);
    }
  }

  function applyAuditFilter(event) {
    event.preventDefault();
    const action = actionInput.trim();
    setActionFilter(action);
    loadLogs(action);
  }

  return (
    <div className="admin-panel">
      <header className="page-intro">
        <p className="eyebrow">SITE MANAGEMENT</p>
        <h1 id="page-heading" className="page-title">Admin tools</h1>
        <p className="lede">Review users, audit activity, and moderate links.</p>
      </header>

      <section className="admin-section" aria-labelledby="moderation-heading">
        <h2 id="moderation-heading">Moderate a link</h2>
        <form
          className="moderation-form"
          aria-label="Moderate short link"
          onSubmit={(event) => { event.preventDefault(); moderate(false); }}
        >
          <label className="field" htmlFor="moderation-code">
            <span>Short code</span>
            <input
              id="moderation-code"
              name="short_code"
              value={code}
              onChange={(event) => { setCode(event.target.value); setModerationError(""); setMessage(""); }}
              autoComplete="off"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck="false"
              maxLength={10}
              placeholder="Example: 4c92"
              required
            />
          </label>
          <div className="moderation-actions">
            <button type="submit" className="button button-danger" disabled={!code.trim() || moderating}>
              {moderating ? "Updating…" : "Disable"}
            </button>
            <button type="button" className="button button-secondary" onClick={() => moderate(true)} disabled={!code.trim() || moderating}>
              Enable
            </button>
          </div>
        </form>
        {moderationError && <p className="notice notice-error" role="alert">{moderationError}</p>}
        {message && <p className="notice notice-success" role="status">{message}</p>}
      </section>

      <section className="admin-section" aria-labelledby="users-heading" aria-busy={usersLoading}>
        <div className="section-heading">
          <div>
            <p className="eyebrow">ACCOUNTS</p>
            <h2 id="users-heading">Users</h2>
          </div>
          <p className="count-label">{users.length}{usersHasMore ? "+" : ""} loaded</p>
        </div>
        {usersError && <p className="notice notice-error" role="alert">{usersError}</p>}
        <div className="table-wrap" role="region" aria-labelledby="users-table-caption" tabIndex={0}>
          <table>
            <caption id="users-table-caption" className="visually-hidden">Registered users</caption>
            <thead>
              <tr>
                <th scope="col">Username</th>
                <th scope="col">Role</th>
                <th scope="col">Links</th>
                <th scope="col">Joined</th>
              </tr>
            </thead>
            <tbody>
              {usersLoading ? (
                <tr><td colSpan={4}>Loading users…</td></tr>
              ) : users.length === 0 ? (
                <tr><td colSpan={4}>No users found.</td></tr>
              ) : users.map((user) => (
                <tr key={user.id}>
                  <th scope="row">{user.username}</th>
                  <td><span className={`status-pill status-${user.role}`}>{user.role}</span></td>
                  <td>{user.link_count}</td>
                  <td><time dateTime={user.created_at}>{formatDate(user.created_at)}</time></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {usersHasMore && (
          <button type="button" className="button button-secondary table-more" onClick={() => loadUsers(users.length, true)} disabled={usersMoreLoading}>
            {usersMoreLoading ? "Loading…" : "Load more users"}
          </button>
        )}
      </section>

      <section className="admin-section" aria-labelledby="audit-heading" aria-busy={logsLoading}>
        <div className="section-heading">
          <div>
            <p className="eyebrow">SECURITY</p>
            <h2 id="audit-heading">Audit log</h2>
          </div>
          <p className="count-label">{logs.length}{logsHasMore ? "+" : ""} loaded</p>
        </div>
        <form className="audit-filter" role="search" aria-label="Filter audit log" onSubmit={applyAuditFilter}>
          <label className="field" htmlFor="audit-action">
            <span>Exact action</span>
            <input
              id="audit-action"
              name="action"
              value={actionInput}
              onChange={(event) => setActionInput(event.target.value)}
              maxLength={40}
              placeholder="For example, link.disable"
            />
          </label>
          <button className="button button-secondary" type="submit">Filter</button>
          {actionFilter && (
            <button
              className="text-button"
              type="button"
              onClick={() => { setActionInput(""); setActionFilter(""); loadLogs(""); }}
            >
              Clear filter
            </button>
          )}
        </form>
        {logsError && <p className="notice notice-error" role="alert">{logsError}</p>}
        <div className="table-wrap" role="region" aria-labelledby="audit-table-caption" tabIndex={0}>
          <table>
            <caption id="audit-table-caption" className="visually-hidden">Security audit events</caption>
            <thead>
              <tr>
                <th scope="col">When</th>
                <th scope="col">Who</th>
                <th scope="col">Action</th>
                <th scope="col">Target</th>
                <th scope="col">IP</th>
                <th scope="col">Details</th>
              </tr>
            </thead>
            <tbody>
              {logsLoading ? (
                <tr><td colSpan={6}>Loading audit events…</td></tr>
              ) : logs.length === 0 ? (
                <tr><td colSpan={6}>No audit events found.</td></tr>
              ) : logs.map((log) => (
                <tr key={log.id}>
                  <td><time dateTime={log.created_at}>{formatDate(log.created_at)}</time></td>
                  <td>{log.actor || "System"}</td>
                  <td><code>{log.action}</code></td>
                  <td>{log.target || "—"}</td>
                  <td>{log.ip || "—"}</td>
                  <td>{log.detail || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {logsHasMore && (
          <button type="button" className="button button-secondary table-more" onClick={() => loadLogs(actionFilter, logs.length, true)} disabled={logsMoreLoading}>
            {logsMoreLoading ? "Loading…" : "Load more events"}
          </button>
        )}
      </section>
    </div>
  );
}
