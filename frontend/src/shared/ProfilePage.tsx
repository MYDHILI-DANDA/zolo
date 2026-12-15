import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const ProfilePage: React.FC = () => {
  const { refreshUser } = useAuth();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [organization, setOrganization] = useState("");
  const [credentials, setCredentials] = useState("");
  const [bio, setBio] = useState("");
  const [email, setEmail] = useState("");
  const [roleDisplay, setRoleDisplay] = useState("");

  useEffect(() => {
    api
      .get<any>("/users/profile")
      .then((p) => {
        setFullName(p.full_name || "");
        setPhone(p.phone || "");
        setOrganization(p.organization || "");
        setCredentials(p.credentials || "");
        setBio(p.bio || "");
        setEmail(p.email || "");
        setRoleDisplay(p.role_display || "");
      })
      .catch((e) => setError(e?.message || "Failed to load profile"))
      .finally(() => setLoading(false));
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      await api.put("/users/profile", {
        full_name: fullName,
        phone,
        organization,
        credentials,
        bio,
      });
      await refreshUser();
      setSuccess("Profile saved to database.");
    } catch (err: any) {
      setError(err?.message || "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Profile</h1>
        <p className="text-sm text-[#5C616B]">
          {email} • {roleDisplay}
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <form onSubmit={save} className="mw-card p-6 space-y-4">
        <div>
          <label className="block text-xs font-semibold mb-1">Full Name</label>
          <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="mw-input" />
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Phone</label>
            <input value={phone} onChange={(e) => setPhone(e.target.value)} className="mw-input" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Organization</label>
            <input value={organization} onChange={(e) => setOrganization(e.target.value)} className="mw-input" />
          </div>
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">Credentials</label>
          <input value={credentials} onChange={(e) => setCredentials(e.target.value)} className="mw-input" />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">Bio / Notes</label>
          <textarea rows={3} value={bio} onChange={(e) => setBio(e.target.value)} className="mw-input" />
        </div>
        <button type="submit" disabled={saving} className="mw-btn-primary">
          <Save className="w-4 h-4" />
          {saving ? "Saving..." : "Save Profile"}
        </button>
      </form>
    </div>
  );
};
