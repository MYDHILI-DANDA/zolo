import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2 } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner } from "../components/StatusStates";

export const OnboardingPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const [role, setRole] = useState<string>(user?.role === "admin" ? "sports_user" : user?.role || "sports_user");
  const [preferredModule, setPreferredModule] = useState<"auto" | "sports" | "infant">("auto");
  const [organization, setOrganization] = useState(user?.organization || "");
  const [credentials, setCredentials] = useState(user?.credentials || "");
  const [bio, setBio] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/auth/onboarding", {
        role: user?.role === "admin" ? undefined : role,
        preferred_module: preferredModule,
        organization,
        credentials,
        bio,
      });
      await refreshUser();
      navigate("/dashboard");
    } catch (err: any) {
      setError(err?.message || "Failed to save onboarding settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F7F6F3] flex items-center justify-center p-4">
      <div className="w-full max-w-xl mw-card p-8">
        <h1 className="text-2xl font-bold">Welcome to MOVEWISE, {user?.full_name}</h1>
        <p className="mt-1 text-sm text-[#5C616B]">
          Confirm your role and workspace preferences before continuing.
        </p>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={submit} className="mt-6 space-y-4">
          {user?.role !== "admin" && (
            <div>
              <label className="block text-xs font-semibold mb-1">Confirm Role</label>
              <select value={role} onChange={(e) => setRole(e.target.value)} className="mw-input">
                <option value="sports_user">Sports User</option>
                <option value="parent">Parent</option>
                <option value="sports_physio">Sports Physiotherapist</option>
                <option value="infant_clinician">Infant Clinician</option>
              </select>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold mb-1">Preferred Starting Module</label>
            <select
              value={preferredModule}
              onChange={(e) => setPreferredModule(e.target.value as any)}
              className="mw-input"
            >
              <option value="auto">Automatic (based on role)</option>
              <option value="sports">Sports Movement Analysis</option>
              <option value="infant">Infant Development Monitoring</option>
            </select>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Organization / Club (Optional)</label>
              <input
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
                className="mw-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Credentials (Optional)</label>
              <input
                value={credentials}
                onChange={(e) => setCredentials(e.target.value)}
                className="mw-input"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Short Note / Goals</label>
            <textarea
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Briefly describe your training or monitoring goals..."
              className="mw-input"
            />
          </div>

          <button type="submit" disabled={saving} className="mw-btn-primary w-full py-2.5">
            <CheckCircle2 className="w-4 h-4" />
            {saving ? "Saving..." : "Complete Setup & Enter Dashboard"}
          </button>
        </form>
      </div>
    </div>
  );
};
