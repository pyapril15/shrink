import { useEffect, useState } from "react";
import { getProviders, githubLoginUrl, login, register } from "./api";

export default function AuthForm({ onAuthed, notice }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(notice || "");
  const [providerError, setProviderError] = useState("");
  const [loading, setLoading] = useState(false);
  const [github, setGithub] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getProviders()
      .then((providers) => {
        if (!cancelled) setGithub(providers.github);
      })
      .catch((requestError) => {
        if (!cancelled) setProviderError(`Could not load sign-in options. ${requestError.message}`);
      });
    return () => { cancelled = true; };
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await (mode === "login" ? login : register)(username.trim(), password);
      onAuthed();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  const isLogin = mode === "login";

  return (
    <form className="auth-card" onSubmit={handleSubmit} aria-labelledby="auth-heading">
      <h2 id="auth-heading">{isLogin ? "Welcome back" : "Create your account"}</h2>
      <p className="form-intro">{isLogin ? "Sign in to manage your links." : "Choose a username and password to get started."}</p>
      {providerError && <p className="notice notice-error" role="alert">{providerError}</p>}

      <label className="field" htmlFor="auth-username">
        <span>Username</span>
        <span id="username-hint" className="field-help">3-30 letters, numbers, or underscores.</span>
        <input
          id="auth-username"
          name="username"
          value={username}
          onChange={(event) => { setUsername(event.target.value); setError(""); }}
          autoComplete="username"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck="false"
          minLength={3}
          maxLength={30}
          pattern="[A-Za-z0-9_]{3,30}"
          aria-describedby="username-hint"
          required
        />
      </label>

      <label className="field" htmlFor="auth-password">
        <span>Password</span>
        <span id="password-hint" className="field-help">8-128 characters.</span>
        <input
          id="auth-password"
          name="password"
          type="password"
          value={password}
          onChange={(event) => { setPassword(event.target.value); setError(""); }}
          autoComplete={isLogin ? "current-password" : "new-password"}
          minLength={8}
          maxLength={128}
          aria-describedby="password-hint"
          required
        />
      </label>

      {error && <p className="notice notice-error" role="alert">{error}</p>}
      <button className="button button-primary" type="submit" disabled={loading}>
        {loading ? "Please wait..." : isLogin ? "Sign in" : "Create account"}
      </button>
      {github && (
        <a className="button button-secondary button-full" href={githubLoginUrl}>Continue with GitHub</a>
      )}
      <p className="auth-switch">
        {isLogin ? "New here?" : "Already have an account?"}{" "}
        <button
          type="button"
          className="text-button"
          onClick={() => { setMode(isLogin ? "register" : "login"); setError(""); }}
        >
          {isLogin ? "Create an account" : "Sign in"}
        </button>
      </p>
    </form>
  );
}
