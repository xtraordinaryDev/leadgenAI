import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import Logo from "../components/Logo";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", company: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await register(form);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <nav className="nav">
        <Logo />
        <div className="nav-links">
          <Link to="/login" className="btn btn-ghost btn-sm">
            Log in
          </Link>
        </div>
      </nav>
      <div className="auth-wrap">
        <form className="card auth-card" onSubmit={submit}>
          <h2>Create your account</h2>
          <p className="sub">Start finding leads in under a minute.</p>
          {error && <div className="error-box">{error}</div>}
          <div className="field">
            <label>Your name</label>
            <input
              className="input"
              value={form.name}
              onChange={set("name")}
              placeholder="Alex Johnson"
              required
              autoFocus
            />
          </div>
          <div className="field">
            <label>Company</label>
            <input
              className="input"
              value={form.company}
              onChange={set("company")}
              placeholder="Bright Pixel Web Design"
            />
          </div>
          <div className="field">
            <label>Email</label>
            <input
              className="input"
              type="email"
              value={form.email}
              onChange={set("email")}
              placeholder="you@agency.com"
              required
            />
          </div>
          <div className="field">
            <label>Password</label>
            <input
              className="input"
              type="password"
              value={form.password}
              onChange={set("password")}
              placeholder="At least 8 characters"
              minLength={8}
              required
            />
          </div>
          <button className="btn btn-primary btn-block" disabled={busy}>
            {busy ? <span className="spinner" /> : "Create account →"}
          </button>
          <div className="auth-switch">
            Already have an account? <Link to="/login">Log in</Link>
          </div>
        </form>
      </div>
    </>
  );
}
