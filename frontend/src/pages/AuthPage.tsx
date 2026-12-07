import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const isRegister = mode === "register";
  const { user, signIn, register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"customer" | "business_owner">("customer");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const location = useLocation();

  if (user) {
    const destination =
      user.role === "admin"
        ? "/admin"
        : user.role === "business_owner"
          ? "/dashboard"
          : "/";
    return <Navigate to={destination} replace />;
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isRegister) {
        await register(fullName, email, password, role);
        navigate(role === "business_owner" ? "/dashboard" : "/", { replace: true });
      } else {
        const authenticatedUser = await signIn(email, password);
        const state = location.state as { from?: { pathname?: string } } | null;
        const destination =
          authenticatedUser.role === "admin"
            ? "/admin"
            : authenticatedUser.role === "business_owner"
              ? "/dashboard"
              : "/";
        navigate(state?.from?.pathname ?? destination, { replace: true });
      }
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page-shell auth-page">
      <section className="auth-card">
        <p className="eyebrow">{isRegister ? "JOIN YOURBRAND" : "WELCOME BACK"}</p>
        <h1>{isRegister ? "Create your account" : "Sign in"}</h1>
        <p className="auth-copy">
          {isRegister
            ? role === "business_owner"
              ? "Create your owner account, then add your business and select its Nigerian state and city from your dashboard."
              : "Discover businesses and places worth exploring."
            : "Sign in to manage your business or account."}
        </p>
        <form className="form-stack" onSubmit={submit}>
          {isRegister && (
            <>
              <label className="filter-field">
                <span>Full name</span>
                <input
                  type="text"
                  autoComplete="name"
                  maxLength={255}
                  required
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                />
              </label>
              <label className="filter-field">
                <span>Account type</span>
                <select
                  value={role}
                  onChange={(event) =>
                    setRole(
                      event.target.value === "business_owner"
                        ? "business_owner"
                        : "customer",
                    )
                  }
                >
                  <option value="customer">Customer</option>
                  <option value="business_owner">Business owner</option>
                </select>
              </label>
            </>
          )}
          <label className="filter-field">
            <span>Email</span>
            <input
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <label className="filter-field">
            <span>Password</span>
            <input
              type="password"
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={isRegister ? 8 : undefined}
              maxLength={128}
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          {error && <p className="error-message" role="alert">{error}</p>}
          <button className="button button-primary full-width" disabled={loading}>
            {loading ? "Please wait…" : isRegister ? "Create account" : "Sign in"}
          </button>
        </form>
        <p className="auth-switch">
          {isRegister ? "Already have an account?" : "New to YourBrand?"}{" "}
          <Link to={isRegister ? "/login" : "/register"}>
            {isRegister ? "Sign in" : "Create an account"}
          </Link>
        </p>
      </section>
    </main>
  );
}
