import { useEffect, useRef, useState } from "react";
import AdminPanel from "./AdminPanel";
import AssistantPanel from "./AssistantPanel";
import AuthForm from "./AuthForm";
import LinkStats from "./LinkStats";
import {
  acceptTokenFromHash,
  deleteLink,
  getMe,
  getStats,
  getToken,
  listLinks,
  logout,
  shorten,
} from "./api";

const PAGE_SIZE = 50;

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleDateString();
}

export default function App() {
  const [notice] = useState(() => acceptTokenFromHash());
  const [authed, setAuthed] = useState(() => Boolean(getToken()));
  const [sessionLoading, setSessionLoading] = useState(() => Boolean(getToken()));
  const [me, setMe] = useState(null);
  const [view, setView] = useState("links");
  const [input, setInput] = useState("");
  const [links, setLinks] = useState([]);
  const [nextLinkOffset, setNextLinkOffset] = useState(0);
  const [linksLoading, setLinksLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMoreLinks, setHasMoreLinks] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [refreshingCode, setRefreshingCode] = useState("");
  const [deletingCode, setDeletingCode] = useState("");
  const [copiedCode, setCopiedCode] = useState("");
  const [openCode, setOpenCode] = useState("");
  const copiedTimer = useRef();

  useEffect(() => {
    const onExpired = () => {
      setAuthed(false);
      setSessionLoading(false);
      setLinks([]);
      setNextLinkOffset(0);
      setHasMoreLinks(false);
      setMe(null);
      setView("links");
      setError("");
    };
    window.addEventListener("auth-expired", onExpired);
    return () => {
      window.removeEventListener("auth-expired", onExpired);
      clearTimeout(copiedTimer.current);
    };
  }, []);

  useEffect(() => {
    document.title = view === "admin"
      ? "Admin tools | Shrink"
      : authed ? "Your links | Shrink" : "Shrink - URL shortener";
  }, [authed, view]);

  useEffect(() => {
    if (!authed) {
      setSessionLoading(false);
      return undefined;
    }

    let cancelled = false;
    setSessionLoading(true);
    setLinksLoading(true);
    setError("");

    Promise.allSettled([getMe(), listLinks(PAGE_SIZE, 0)]).then(([userResult, linksResult]) => {
      if (cancelled) return;

      const failures = [];
      if (userResult.status === "fulfilled") {
        setMe(userResult.value);
      } else {
        failures.push(userResult.reason.message);
      }

      if (linksResult.status === "fulfilled") {
        setLinks(linksResult.value);
        setNextLinkOffset(linksResult.value.length);
        setHasMoreLinks(linksResult.value.length === PAGE_SIZE);
      } else {
        failures.push(linksResult.reason.message);
      }

      if (failures.length) setError(failures.join(" "));
    }).finally(() => {
      if (!cancelled) {
        setSessionLoading(false);
        setLinksLoading(false);
      }
    });

    return () => { cancelled = true; };
  }, [authed]);

  function handleLogout() {
    logout();
    setAuthed(false);
    setSessionLoading(false);
    setLinks([]);
    setNextLinkOffset(0);
    setMe(null);
    setView("links");
    setOpenCode("");
    setHasMoreLinks(false);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const created = await shorten(input.trim());
      setLinks((current) => [
        created,
        ...current.filter((link) => link.short_code !== created.short_code),
      ]);
      setHasMoreLinks((hasMore) => hasMore || links.length >= PAGE_SIZE);
      setInput("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  async function createAssistantLink(url) {
    const created = await shorten(url);
    setLinks((current) => [
      created,
      ...current.filter((link) => link.short_code !== created.short_code),
    ]);
    setHasMoreLinks((hasMore) => hasMore || links.length >= PAGE_SIZE);
  }

  async function deleteAssistantLink(code) {
    await deleteLink(code);
    setLinks((current) => current.filter((link) => link.short_code !== code));
    setNextLinkOffset((offset) => Math.max(0, offset - 1));
    if (openCode === code) setOpenCode("");
  }

  async function refresh(code) {
    setError("");
    setRefreshingCode(code);
    try {
      const fresh = await getStats(code);
      setLinks((current) => current.map((link) => (
        link.short_code === code ? fresh : link
      )));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setRefreshingCode("");
    }
  }

  async function remove(code) {
    if (!window.confirm(`Delete ${code}? Its short link will stop working and its stats are removed.`)) return;
    setError("");
    setDeletingCode(code);
    try {
      await deleteLink(code);
      setLinks((current) => current.filter((link) => link.short_code !== code));
      setNextLinkOffset((offset) => Math.max(0, offset - 1));
      if (openCode === code) setOpenCode("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setDeletingCode("");
    }
  }

  async function copy(link) {
    setError("");
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("Clipboard access is unavailable. Copy the short link manually.");
      }
      await navigator.clipboard.writeText(link.short_url);
      setCopiedCode(link.short_code);
      clearTimeout(copiedTimer.current);
      copiedTimer.current = setTimeout(() => setCopiedCode(""), 1800);
    } catch (copyError) {
      setError(copyError.message || "Could not copy the short link. Copy it manually.");
    }
  }

  async function loadMoreLinks() {
    setError("");
    setLoadingMore(true);
    try {
      const page = await listLinks(PAGE_SIZE, nextLinkOffset);
      setLinks((current) => {
        const existing = new Set(current.map((link) => link.short_code));
        return [...current, ...page.filter((link) => !existing.has(link.short_code))];
      });
      setNextLinkOffset((offset) => offset + page.length);
      setHasMoreLinks(page.length === PAGE_SIZE);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoadingMore(false);
    }
  }

  if (sessionLoading) {
    return (
      <main className="shell">
        <h1 className="brand-title">Shrink</h1>
        <p role="status">Loading your account…</p>
      </main>
    );
  }

  if (!authed) {
    return (
      <main className="shell">
        <a className="skip-link" href="#welcome-heading">Skip to content</a>
        <header className="brand">
          <a href="/" aria-label="Shrink home">Shrink<span aria-hidden="true">.</span></a>
          <p>Short links, with the details that matter.</p>
        </header>
        <section id="main-content" aria-labelledby="welcome-heading">
          <h1 id="welcome-heading" className="page-title" tabIndex={-1}>Make every link count.</h1>
          <p className="lede">Create a free account to shorten links and follow their performance.</p>
          <AuthForm onAuthed={() => setAuthed(true)} notice={notice} />
        </section>
      </main>
    );
  }

  return (
    <main className="shell">
      <a className="skip-link" href="#page-heading">Skip to content</a>
      <header className="app-bar">
        <a className="brand-name" href="/" aria-label="Shrink home">Shrink<span aria-hidden="true">.</span></a>
        <nav className="account-nav" aria-label="Account">
          {me && <span className="account-name">Signed in as <strong>{me.username}</strong></span>}
          {me?.role === "admin" && (
            <button
              type="button"
              className="button button-secondary"
              aria-pressed={view === "admin"}
              onClick={() => setView((current) => current === "admin" ? "links" : "admin")}
            >
              {view === "admin" ? "My links" : "Admin"}
            </button>
          )}
          <button type="button" className="button button-secondary" onClick={handleLogout}>
            Log out
          </button>
        </nav>
      </header>

      <section id="main-content" aria-labelledby="page-heading">
        {view === "admin" ? (
          <AdminPanel />
        ) : (
          <>
            <div className="page-intro">
              <p className="eyebrow">YOUR LINK WORKSPACE</p>
              <h1 id="page-heading" className="page-title" tabIndex={-1}>Make every link count.</h1>
              <p className="lede">Shorten a destination and see how people use it.</p>
            </div>

            <form className="shorten-form" onSubmit={handleSubmit} aria-labelledby="shorten-heading">
              <h2 id="shorten-heading">Create a short link</h2>
              <label htmlFor="destination-url">Destination URL</label>
              <p id="url-help" className="field-help">Enter a full URL starting with http:// or https://.</p>
              <div className="form-row">
                <input
                  id="destination-url"
                  name="url"
                  type="url"
                  autoComplete="url"
                  autoCapitalize="none"
                  autoCorrect="off"
                  spellCheck="false"
                  placeholder="https://example.com/article"
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  aria-describedby="url-help"
                  required
                />
                <button className="button button-primary" type="submit" disabled={loading}>
                  {loading ? "Creating…" : "Shorten link"}
                </button>
              </div>
            </form>

            <AssistantPanel
              onCreateLink={createAssistantLink}
              onDeleteLink={deleteAssistantLink}
            />

            {error && <p className="notice notice-error" role="alert">{error}</p>}

            <section className="links-section" aria-labelledby="links-heading" aria-busy={linksLoading}>
              <div className="section-heading">
                <div>
                  <p className="eyebrow">YOUR LIBRARY</p>
                  <h2 id="links-heading">Your links</h2>
                </div>
                {!linksLoading && <p className="count-label">{links.length}{hasMoreLinks ? "+" : ""} links</p>}
              </div>

              {linksLoading ? (
                <p className="empty-state" role="status">Loading your links…</p>
              ) : links.length === 0 ? (
                <p className="empty-state">Your links will show up here after you create one.</p>
              ) : (
                <>
                  <ul className="link-list" role="list">
                    {links.map((link) => {
                      const statsId = `stats-${link.short_code}`;
                      return (
                        <li className="link-card" key={link.short_code}>
                          <article>
                            <div className="link-card-heading">
                              <div className="link-card-title">
                                <h3>
                                  <a className="short-link" href={link.short_url} target="_blank" rel="noopener noreferrer">
                                    {link.short_url}
                                    <span className="visually-hidden"> (opens in a new tab)</span>
                                  </a>
                                </h3>
                                {link.created_at && <time className="created-at" dateTime={link.created_at}>{formatDate(link.created_at)}</time>}
                              </div>
                              <button
                                type="button"
                                className="button button-secondary"
                                onClick={() => copy(link)}
                                aria-label={`Copy short link ${link.short_code}`}
                              >
                                {copiedCode === link.short_code ? "Copied" : "Copy"}
                              </button>
                            </div>

                            <p className="original-url"><a href={link.original_url} target="_blank" rel="noopener noreferrer">{link.original_url}</a></p>

                            <div className="link-card-footer">
                              <span className="click-count">
                                <strong>{link.click_count}</strong> {link.click_count === 1 ? "click" : "clicks"}
                              </span>
                              {!link.is_active && <span className="status-pill status-disabled">Disabled by an administrator</span>}
                              <div className="link-actions">
                                <button
                                  type="button"
                                  className="text-button"
                                  onClick={() => refresh(link.short_code)}
                                  disabled={refreshingCode === link.short_code}
                                >
                                  {refreshingCode === link.short_code ? "Refreshing…" : "Refresh"}
                                </button>
                                <button
                                  type="button"
                                  className="text-button"
                                  aria-expanded={openCode === link.short_code}
                                  aria-controls={statsId}
                                  onClick={() => setOpenCode((current) => current === link.short_code ? "" : link.short_code)}
                                >
                                  {openCode === link.short_code ? "Hide analytics" : "View analytics"}
                                </button>
                                <button
                                  type="button"
                                  className="text-button text-danger"
                                  onClick={() => remove(link.short_code)}
                                  disabled={deletingCode === link.short_code}
                                >
                                  {deletingCode === link.short_code ? "Deleting…" : "Delete"}
                                </button>
                              </div>
                            </div>
                            {openCode === link.short_code && (
                              <div id={statsId}>
                                <LinkStats
                                  code={link.short_code}
                                  onClicks={() => refresh(link.short_code)}
                                />
                              </div>
                            )}
                          </article>
                        </li>
                      );
                    })}
                  </ul>

                  {hasMoreLinks && (
                    <div className="load-more">
                      <button type="button" className="button button-secondary" onClick={loadMoreLinks} disabled={loadingMore}>
                        {loadingMore ? "Loading…" : "Load more links"}
                      </button>
                    </div>
                  )}
                </>
              )}
            </section>
          </>
        )}
      </section>
    </main>
  );
}
