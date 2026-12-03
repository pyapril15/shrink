import { useRef, useState } from "react";
import { assistantChat } from "./api";

const QUICK_PROMPTS = [
  "Summarize my click analytics for the last 30 days.",
  "Which links look safe to clean up?",
];

export default function AssistantPanel({ onCreateLink, onDeleteLink }) {
  const [messages, setMessages] = useState([
    {
      id: 0,
      role: "assistant",
      content: "I can summarize your link activity, suggest cleanup, or prepare a short link for your approval.",
      actions: [],
    },
  ]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [busyAction, setBusyAction] = useState("");
  const [actionResults, setActionResults] = useState({});
  const nextId = useRef(1);
  const composer = useRef(null);

  async function sendMessage(event) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || loading) return;

    const history = messages
      .filter((item) => item.id !== 0)
      .slice(-6)
      .map(({ role, content }) => ({ role, content }));
    setMessages((current) => [
      ...current,
      { id: nextId.current++, role: "user", content: message, actions: [] },
    ]);
    setDraft("");
    setError("");
    setLoading(true);

    try {
      const response = await assistantChat({ message, history });
      setMessages((current) => [
        ...current,
        {
          id: nextId.current++,
          role: "assistant",
          content: response.message,
          actions: response.actions,
        },
      ]);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  function handleComposerKeyDown(event) {
    if (event.key !== "Enter" || event.shiftKey) return;
    event.preventDefault();
    if (event.isComposing || event.keyCode === 229) return;
    event.currentTarget.form?.requestSubmit();
  }

  async function applyAction(messageId, actionIndex, action) {
    const key = `${messageId}-${actionIndex}`;
    if (busyAction || actionResults[key]) return;

    if (action.type === "delete_link" && !window.confirm(
      `Delete ${action.short_code}? The link and its analytics will be removed. This cannot be undone.`,
    )) {
      setActionResults((current) => ({ ...current, [key]: "Cancelled; no changes made." }));
      return;
    }

    setBusyAction(key);
    setError("");
    try {
      if (action.type === "create_link") {
        await onCreateLink(action.url);
      } else {
        await onDeleteLink(action.short_code);
      }
      setActionResults((current) => ({ ...current, [key]: "Done." }));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyAction("");
    }
  }

  return (
    <section className="assistant-panel" aria-labelledby="assistant-heading">
      <div className="assistant-heading">
        <div>
          <p className="eyebrow">GEMINI AI</p>
          <h2 id="assistant-heading">Link assistant</h2>
        </div>
        <span className="assistant-badge">Suggestions need your approval</span>
      </div>

      <p className="assistant-privacy" id="assistant-privacy">
        Your prompt and recent conversation (including any URLs you type), selected link codes, and
        aggregate click metrics are sent to Google Gemini. The app does not add stored destination
        URLs, credentials, or your account name/ID to that context. Avoid including secrets; link
        changes are never applied until you confirm.
      </p>

      <div className="assistant-prompts">
        {QUICK_PROMPTS.map((prompt) => (
          <button
            className="button button-secondary"
            key={prompt}
            type="button"
            onClick={() => {
              setDraft(prompt);
              composer.current?.focus();
            }}
          >
            {prompt}
          </button>
        ))}
      </div>

      <ol
        className="assistant-messages"
        role="log"
        aria-label="Assistant conversation"
        aria-live="polite"
        aria-relevant="additions"
      >
        {messages.map((item) => (
          <li className={`assistant-message assistant-message-${item.role}`} key={item.id}>
            <p className="assistant-speaker">{item.role === "user" ? "You" : "Gemini assistant"}</p>
            <p className="assistant-content">{item.content}</p>
            {item.actions.map((action, index) => {
              const key = `${item.id}-${index}`;
              const result = actionResults[key];
              return (
                <div className="assistant-action" key={key}>
                  <p>{action.reason}</p>
                  {action.type === "create_link" && <code>{action.url}</code>}
                  {action.type === "delete_link" && <code>/{action.short_code}</code>}
                  <button
                    className={action.type === "delete_link" ? "button button-danger" : "button button-primary"}
                    type="button"
                    disabled={Boolean(busyAction || result)}
                    onClick={() => applyAction(item.id, index, action)}
                  >
                    {busyAction === key
                      ? "Applying…"
                      : result || (action.type === "create_link" ? "Confirm and create link" : "Review and delete link")}
                  </button>
                </div>
              );
            })}
          </li>
        ))}
        {loading && <li className="assistant-loading" role="status">Gemini is thinking…</li>}
      </ol>

      {error && <p className="notice notice-error" role="alert">{error}</p>}

      <form className="assistant-form" onSubmit={sendMessage} aria-labelledby="assistant-message-label">
        <label id="assistant-message-label" htmlFor="assistant-message">Message the assistant</label>
        <textarea
          ref={composer}
          id="assistant-message"
          name="message"
          rows="3"
          maxLength="2000"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={handleComposerKeyDown}
          aria-describedby="assistant-message-help assistant-privacy"
          placeholder="Ask about your links or paste a URL to prepare a short link."
          required
        />
        <div className="assistant-form-footer">
          <p id="assistant-message-help">Enter to send; Shift+Enter for a new line. Maximum 2,000 characters.</p>
          <button className="button button-primary" type="submit" disabled={loading || !draft.trim()}>
            {loading ? "Sending…" : "Send"}
          </button>
        </div>
      </form>
    </section>
  );
}
