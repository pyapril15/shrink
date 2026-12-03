import { useEffect, useState } from "react";
import { getProviders, githubLoginUrl, login, register } from "./api";

export default function AuthForm({ onAuthed, notice }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(notice || "");
  const [loading, setLoading] = useState(false);
  const [github, setGithub] = useState(false);

  // Only show "Continue with GitHub" if the server has it configured
  useEffect(() => {
    getProviders().then((p) => setGithub(p.github)).catch(() => {});
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await (mode === "login" ? login : register)(username.trim(), password);
      onAuthed();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const isLogin = mode === "login";

  return (
    <form className="auth" onSubmit={handleSubmit}>
      <h2>{isLogin ? "Log in" : "Create your account"}</h2>
      <label>
        Username
        <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
      </label>
      <label>
        Password
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
          autoComplete={isLogin ? "current-password" : "new-password"} required />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <button disabled={loading}>{loading ? "Please wait..." : isLogin ? "Log in" : "Create account"}</button>
      {github && (
        <a className="button-link" href={githubLoginUrl}>Continue with GitHub</a>
      )}
      <p className="switch">
        {isLogin ? "New here?" : "Already have an account?"}{" "}
        <button type="button" className="link" onClick={() => { setMode(isLogin ? "register" : "login"); setError(""); }}>
          {isLogin ? "Create an account" : "Log in"}
        </button>
      </p>
    </form>
  );
}
