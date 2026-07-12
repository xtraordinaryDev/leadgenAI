import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import Logo from "../components/Logo";

export default function Login() {
  const { login, demoLogin } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [demoBusy, setDemoBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const enterDemo = async () => {
    setError("");
    setDemoBusy(true);
    try {
      await demoLogin();
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setDemoBusy(false);
    }
  };

  return (
    <>
      <nav className="nav">
        <Logo />
        <div className="nav-links">
          <Link to="/register" className="btn btn-ghost btn-sm">
            Create account
          </Link>
        </div>
      </nav>
      <div className="auth-wrap">
        <form className="card auth-card" onSubmit={submit}>
          <h2>Welcome back</h2>
          <p className="sub">Log in to your lead pipeline.</p>
          {error && <div className="error-box">{error}</div>}
          <div className="field">
            <label>Email</label>
            <input
              className="input"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@agency.com"
              required
              autoFocus
            />
          </div>
          <div className="field">
            <label>Password</label>
            <input
              className="input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>
          <button className="btn btn-primary btn-block" disabled={busy}>
            {busy ? <span className="spinner" /> : "Log in"}
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-block"
            onClick={enterDemo}
            disabled={demoBusy}
          >
            {demoBusy ? <span className="spinner" /> : "Try the demo — no sign-up"}
          </button>
          <div className="auth-switch">
            New here? <Link to="/register">Create a free account</Link>
          </div>
        </form>
      </div>
    </>
  );
}
