import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { KeyRound, Trash2 } from "lucide-react";
import { api, setStoredToken } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner, SuccessBanner } from "../components/StatusStates";

export const AccountSettingsPage: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await api.post<{ message: string; access_token: string }>(
        "/auth/change-password",
        { current_password: currentPassword, new_password: newPassword }
      );
      setStoredToken(res.access_token);
      setCurrentPassword("");
      setNewPassword("");
      setMsg(res.message);
    } catch (err: any) {
      setError(err?.message || "Password change failed.");
    }
  };

  const deleteAccount = async () => {
    try {
      await api.delete("/auth/account");
      await logout();
      navigate("/");
    } catch (err: any) {
      setError(err?.message || "Account deletion failed.");
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Account Settings</h1>
        <p className="text-sm text-[#5C616B]">Manage password security and account lifecycle for {user?.email}.</p>
      </div>

      {error && <ErrorBanner message={error} />}
      {msg && <SuccessBanner message={msg} />}

      <form onSubmit={changePassword} className="mw-card p-6 space-y-4">
        <h2 className="font-semibold flex items-center gap-2">
          <KeyRound className="w-4 h-4 text-[#EA580C]" /> Change Password
        </h2>
        <div>
          <label className="block text-xs font-semibold mb-1">Current Password</label>
          <input
            type="password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            className="mw-input"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">
            New Password (min 8 chars, include letter & number)
          </label>
          <input
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="mw-input"
          />
        </div>
        <button type="submit" className="mw-btn-primary">
          Update Password
        </button>
      </form>

      <div className="mw-card p-6 border-red-200 space-y-3">
        <h2 className="font-semibold text-red-700 flex items-center gap-2">
          <Trash2 className="w-4 h-4" /> Danger Zone — Delete Account
        </h2>
        <p className="text-xs text-[#5C616B]">
          Permanently deletes your user record, sessions, infant profiles, and notifications. This
          cannot be undone.
        </p>
        {!confirmDelete ? (
          <button
            onClick={() => setConfirmDelete(true)}
            className="mw-btn-secondary text-red-700 border-red-200"
          >
            Request Account Deletion
          </button>
        ) : (
          <div className="flex items-center gap-3">
            <button onClick={deleteAccount} className="mw-btn-primary bg-red-600 hover:bg-red-700">
              Confirm Permanent Deletion
            </button>
            <button onClick={() => setConfirmDelete(false)} className="mw-btn-secondary">
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
