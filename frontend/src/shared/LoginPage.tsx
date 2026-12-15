import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, LogIn } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner } from "../components/StatusStates";

interface DemoAccount {
  role: string;
  label: string;
  email: string;
}

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);
  const [demoPassword, setDemoPassword] = useState("MovewiseDemo!2026");

  useEffect(() => {
    api
      .get<{ accounts: DemoAccount[]; password: string }>("/demo/accounts")
      .then((res) => {
        setDemoAccounts(res.accounts);
        setDemoPassword(res.password);
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await login(email, password);
      navigate(user.onboarding_completed ? "/dashboard" : "/onboarding");
    } catch (err: any) {
      setError(err?.message || "Invalid email or password.");
    } finally {
      setSubmitting(false);
    }
  };

  const quickDemoLogin = async (demoEmail: string) => {
    setError(null);
    setSubmitting(true);
    try {
      await login(demoEmail, demoPassword);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err?.message || "Demo login failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F7F6F3] flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid md:grid-cols-2 gap-6">
        <div className="mw-card p-8">
          <Link to="/" className="text-sm font-bold text-[#EA580C]">
            ← Back to MOVEWISE
          </Link>
          <h1 className="mt-4 text-2xl font-bold">Sign in to MOVEWISE</h1>
          <p className="mt-1 text-sm text-[#5C616B]">
            Access your Sports Movement or Infant Development workspace.
          </p>

          {error && (
            <div className="mt-4">
              <ErrorBanner message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#343942] mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="mw-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#343942] mb-1">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="mw-input"
              />
            </div>
            <button type="submit" disabled={submitting} className="mw-btn-primary w-full py-2.5">
              <LogIn className="w-4 h-4" />
              {submitting ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <p className="mt-5 text-xs text-[#5C616B] text-center">
            Need an account?{" "}
            <Link to="/register" className="font-semibold text-[#EA580C] hover:underline">
              Create one here
            </Link>
          </p>
        </div>

        <div className="rounded-xl bg-[#181A1F] text-white p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#F97316]">
              <Lock className="w-4 h-4" /> Synthetic Demo Accounts
            </div>
            <h2 className="mt-2 text-xl font-bold">One-Click Role Exploration</h2>
            <p className="mt-2 text-xs text-gray-300">
              All demo records are clearly labelled synthetic datasets for functional testing.
              Password: <code className="text-[#F97316]">{demoPassword}</code>
            </p>

            <div className="mt-5 space-y-2.5">
              {demoAccounts.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  disabled={submitting}
                  onClick={() => quickDemoLogin(acc.email)}
                  className="w-full text-left rounded-lg border border-[#343942] bg-[#242830] hover:border-[#EA580C] px-4 py-2.5 transition"
                >
                  <div className="text-sm font-semibold">{acc.label}</div>
                  <div className="text-xs text-gray-400">{acc.email}</div>
                </button>
              ))}
            </div>
          </div>
          <div className="mt-6 text-[11px] text-gray-400">
            Role isolation is strictly enforced on all API endpoints.
          </div>
        </div>
      </div>
    </div>
  );
};
