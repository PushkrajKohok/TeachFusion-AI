"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { login, register } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [tab, setTab] = useState("login");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  /* form state */
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
      router.push("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);
    try {
      await register(name, email, password);
      setSuccess("Account created! Switch to Login.");
      setTab("login");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      {/* animated plasma background */}
      <div className="animated-bg" />

      <div className="login-card glass">
        <div className="logo">TeachFusion AI</div>
        <p className="subtitle">AI-powered teaching intelligence</p>

        {/* tab switcher */}
        <div className="tab-row">
          <button
            className={`tab-btn ${tab === "login" ? "active" : ""}`}
            onClick={() => { setTab("login"); setError(""); setSuccess(""); }}
          >
            Login
          </button>
          <button
            className={`tab-btn ${tab === "register" ? "active" : ""}`}
            onClick={() => { setTab("register"); setError(""); setSuccess(""); }}
          >
            Register
          </button>
        </div>

        {error && <div className="alert alert-error mb-md">{error}</div>}
        {success && <div className="alert alert-success mb-md">{success}</div>}

        {tab === "login" ? (
          <form className="form-stack" onSubmit={handleLogin}>
            <div className="input-group">
              <label htmlFor="login-email">Email</label>
              <input
                id="login-email"
                className="input-field"
                type="email"
                placeholder="professor@university.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="input-group">
              <label htmlFor="login-pass">Password</label>
              <input
                id="login-pass"
                className="input-field"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <button className="btn btn-primary w-full mt-sm" disabled={loading}>
              {loading ? <span className="spinner" /> : "Login"}
            </button>
            <p className="text-center text-sm text-muted mt-sm">
              Don&apos;t have an account?{" "}
              <a href="#" onClick={(e) => { e.preventDefault(); setTab("register"); }}>
                Register
              </a>
            </p>
          </form>
        ) : (
          <form className="form-stack" onSubmit={handleRegister}>
            <div className="input-group">
              <label htmlFor="reg-name">Full Name</label>
              <input
                id="reg-name"
                className="input-field"
                type="text"
                placeholder="Dr. Jane Smith"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
            <div className="input-group">
              <label htmlFor="reg-email">Email</label>
              <input
                id="reg-email"
                className="input-field"
                type="email"
                placeholder="professor@university.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="input-group">
              <label htmlFor="reg-pass">Password</label>
              <input
                id="reg-pass"
                className="input-field"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <button className="btn btn-primary w-full mt-sm" disabled={loading}>
              {loading ? <span className="spinner" /> : "Create Account"}
            </button>
            <p className="text-center text-sm text-muted mt-sm">
              Already have an account?{" "}
              <a href="#" onClick={(e) => { e.preventDefault(); setTab("login"); }}>
                Login
              </a>
            </p>
          </form>
        )}
      </div>
    </div>
  );
}
