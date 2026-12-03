import { useEffect, useState } from "react";
import AdminPanel from "./AdminPanel";
import AuthForm from "./AuthForm";
import LinkStats from "./LinkStats";
import { acceptTokenFromHash, deleteLink, getMe, getStats, getToken, listLinks, logout, shorten } from "./api";

export default function App() {
  // Runs once: picks up a token returned by "Login with GitHub" before we decide who is logged in
  const [notice] = useState(() => acceptTokenFromHash());
  const [authed, setAuthed] = useState(() => !!getToken());
  const [me, setMe] = useState(null);
  const [view, setView] = useState("links");
  const [input, setInput] = useState("");
  const [links, setLinks] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState("");
  const [openCode, setOpenCode] = useState(""); // which link's stats panel is open

  // If any request gets a 401 (expired token), api.js fires this event
  useEffect(() => {
    const onExpired = () => { setAuthed(false); setLinks([]); setMe(null); };
    window.addEventListener("auth-expired", onExpired);
    return () => window.removeEventListener("auth-expired", onExpired);
  }, []);

  // Load the user's own data whenever they become logged in
  useEffect(() => {
    if (!authed) return;
    getMe().then(setMe).catch(() => {});
    listLinks().then(setLinks).catch(() => {});
  }, [authed]);

  function handleLogout() {
    logout();
    setAuthed(false); setLinks([]); setMe(null); setView("links"); setOpenCode("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(""); setLoading(true);
    try {
      const created = await shorten(input.trim());
      setLinks([created, ...links]);
      setInput("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function refresh(code) {
    try {
      const fresh = await getStats(code);
      setLinks(links.map((l) => (l.short_code === code ? fresh : l)));
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(code) {
    if (!window.confirm(`Delete ${code}? Its short link will stop working and its stats are removed.`)) return;
    try {
      await deleteLink(code);
      setLinks(links.filter((l) => l.short_code !== code));
      if (openCode === code) setOpenCode("");
    } catch (err) {
      setError(err.message);
    }
  }

  async function copy(text) {
    await navigator.clipboard.writeText(text);
    setCopied(text);
    setTimeout(() => setCopied(""), 1500);
  }

  if (!authed) {
    return (
      <main>
        <h1>Shrink</h1>
        <p className="lede">Short links you can keep track of.</p>
        <AuthForm onAuthed={() => setAuthed(true)} notice={notice} />
      </main>
    );
  }

  return (
    <main>
      <header className="bar">
        <span>{me && <>Signed in as <strong>{me.username}</strong></>}</span>
        <span className="bar-actions">
          {me?.role === "admin" && (
            <button className="ghost" onClick={() => setView(view === "admin" ? "links" : "admin")}>
              {view === "admin" ? "Back to links" : "Admin"}
            </button>
          )}
          <button className="ghost" onClick={handleLogout}>Log out</button>
        </span>
      </header>

      <h1>Shrink</h1>
      {view === "admin" ? (
        <AdminPanel />
      ) : (
        <>
          <p className="lede">Paste a long link. Get a short one.</p>
          <form onSubmit={handleSubmit}>
            <input type="text" placeholder="https://example.com/a/very/long/page" value={input}
              onChange={(e) => setInput(e.target.value)} aria-label="Link to shorten" required />
            <button disabled={loading}>{loading ? "Shortening..." : "Shorten link"}</button>
          </form>

          {error && <p className="error" role="alert">{error}</p>}

          {links.length === 0 ? (
            <p className="empty">You haven't shortened any links yet.</p>
          ) : (
            <ul>
              {links.map((l) => (
                <li key={l.short_code}>
                  <div className="top">
                    <a href={l.short_url} target="_blank" rel="noreferrer" className="short">{l.short_url}</a>
                    <button className="ghost" onClick={() => copy(l.short_url)}>
                      {copied === l.short_url ? "Copied" : "Copy"}
                    </button>
                  </div>
                  <p className="original">{l.original_url}</p>
                  {!l.is_active && <p className="error">Disabled by an administrator</p>}
                  <p className="meta">
                    {l.click_count} {l.click_count === 1 ? "click" : "clicks"}
                    <button className="link" onClick={() => refresh(l.short_code)}>Refresh clicks</button>
                    <button className="link" aria-expanded={openCode === l.short_code}
                      onClick={() => setOpenCode(openCode === l.short_code ? "" : l.short_code)}>
                      {openCode === l.short_code ? "Hide stats" : "View stats"}
                    </button>
                    <button className="link danger" onClick={() => remove(l.short_code)}>Delete</button>
                  </p>
                  {openCode === l.short_code && <LinkStats code={l.short_code} />}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </main>
  );
}
