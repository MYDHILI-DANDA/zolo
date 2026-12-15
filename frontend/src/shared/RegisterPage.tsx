import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner } from "../components/StatusStates";

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("sports_user");
  const [organization, setOrganization] = useState("");
  const [credentials, setCredentials] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({
        full_name: fullName,
        email,
        password,
        role,
        organization: organization || undefined,
        credentials: credentials || undefined,
      });
      navigate("/onboarding");
    } catch (err: any) {
      setError(err?.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F7F6F3] flex items-center justify-center p-4">
      <div className="w-full max-w-lg mw-card p-8">
        <Link to="/" className="text-sm font-bold text-[#EA580C]">
          ← Back to MOVEWISE
        </Link>
        <h1 className="mt-4 text-2xl font-bold">Create your MOVEWISE account</h1>
        <p className="mt-1 text-sm text-[#5C616B]">
          Choose your role to initialize strict module permissions.
        </p>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Full Name</label>
            <input
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Alex Rivera"
              className="mw-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="alex@example.com"
              className="mw-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">
              Password (min 8 chars, include letters & numbers)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="StrongPass123"
              className="mw-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Primary Role</label>
            <select value={role} onChange={(e) => setRole(e.target.value)} className="mw-input">
              <option value="sports_user">Sports User (Student / Athlete / Gym-goer)</option>
              <option value="parent">Parent / Guardian (Infant Monitoring)</option>
              <option value="sports_physio">Sports Physiotherapist</option>
              <option value="infant_clinician">Infant Clinician (Paediatrician / Neurologist / PT)</option>
            </select>
          </div>
          {(role === "sports_physio" || role === "infant_clinician") && (
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold mb-1">Clinic / Organization</label>
                <input
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  className="mw-input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Credentials</label>
                <input
                  value={credentials}
                  onChange={(e) => setCredentials(e.target.value)}
                  placeholder="DPT / MD"
                  className="mw-input"
                />
              </div>
            </div>
          )}
          <button type="submit" disabled={submitting} className="mw-btn-primary w-full py-2.5">
            <UserPlus className="w-4 h-4" />
            {submitting ? "Creating account..." : "Create Account"}
          </button>
        </form>

        <p className="mt-5 text-xs text-[#5C616B] text-center">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-[#EA580C] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
