import { useEffect, useState } from "react";
import { adminAudit, adminSetLink, adminUsers } from "./api";

const when = (iso) => new Date(iso + "Z").toLocaleString(); // the API sends UTC without a zone

export default function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [code, setCode] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadLogs = () => adminAudit().then(setLogs).catch((e) => setError(e.message));
  useEffect(() => {
    adminUsers().then(setUsers).catch((e) => setError(e.message));
    loadLogs();
  }, []);

  async function moderate(enabled) {
    setError(""); setMessage("");
    try {
      const link = await adminSetLink(code.trim(), enabled);
      setMessage(`${link.short_code} is now ${link.is_active ? "enabled" : "disabled"}.`);
      loadLogs();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div className="admin">
      <h2>Admin</h2>
      {error && <p className="error" role="alert">{error}</p>}

      <section>
        <h3>Moderate a link</h3>
        <div className="row">
          <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="short code, e.g. 4c92" aria-label="Short code" />
          <button type="button" onClick={() => moderate(false)} disabled={!code.trim()}>Disable</button>
          <button type="button" className="ghost" onClick={() => moderate(true)} disabled={!code.trim()}>Enable</button>
        </div>
        {message && <p role="status">{message}</p>}
      </section>

      <section>
        <h3>Users ({users.length})</h3>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Username</th><th>Role</th><th>Links</th><th>Joined</th></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}><td>{u.username}</td><td>{u.role}</td><td>{u.link_count}</td><td>{when(u.created_at)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h3>Audit log (latest 50)</h3>
        <div className="table-wrap">
          <table>
            <thead><tr><th>When</th><th>Who</th><th>Action</th><th>Target</th><th>IP</th></tr></thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td>{when(l.created_at)}</td><td>{l.actor || "-"}</td><td>{l.action}</td><td>{l.target || ""}</td><td>{l.ip || ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
