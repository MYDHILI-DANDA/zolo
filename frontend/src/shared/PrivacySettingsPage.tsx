import React, { useEffect, useState } from "react";
import { Shield, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const PrivacySettingsPage: React.FC = () => {
  const { refreshUser } = useAuth();
  const [loading, setLoading] = useState(true);
  const [allowLocalAnalytics, setAllowLocalAnalytics] = useState(true);
  const [allowVideoRetention, setAllowVideoRetention] = useState(false);
  const [retainedSports, setRetainedSports] = useState(0);
  const [retainedInfant, setRetainedInfant] = useState(0);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const s = await api.get<any>("/privacy/settings");
      setAllowLocalAnalytics(s.allow_local_analytics);
      setAllowVideoRetention(s.allow_video_retention);
      setRetainedSports(s.retained_sports_videos);
      setRetainedInfant(s.retained_infant_videos);
    } catch (e: any) {
      setError(e?.message || "Failed to load privacy settings.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const save = async () => {
    setError(null);
    setMsg(null);
    try {
      const s = await api.put<any>("/privacy/settings", {
        allow_local_analytics: allowLocalAnalytics,
        allow_video_retention: allowVideoRetention,
      });
      setAllowLocalAnalytics(s.allow_local_analytics);
      setAllowVideoRetention(s.allow_video_retention);
      await refreshUser();
      setMsg("Privacy preferences updated.");
    } catch (e: any) {
      setError(e?.message || "Update failed.");
    }
  };

  const purgeVideos = async () => {
    setError(null);
    setMsg(null);
    try {
      const res = await api.delete<{ message: string; deleted_files: number }>("/privacy/videos");
      setMsg(`${res.message} (${res.deleted_files} file(s) removed).`);
      await load();
    } catch (e: any) {
      setError(e?.message || "Failed to purge retained videos.");
    }
  };

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Shield className="w-6 h-6 text-[#EA580C]" /> Privacy & Video Retention Settings
        </h1>
        <p className="text-sm text-[#5C616B]">
          MOVEWISE processes pose landmarks locally in your browser and never retains raw videos by
          default.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {msg && <SuccessBanner message={msg} />}

      <div className="mw-card p-6 space-y-5">
        <label className="flex items-start gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={allowLocalAnalytics}
            onChange={(e) => setAllowLocalAnalytics(e.target.checked)}
            className="mt-1 h-4 w-4 accent-[#EA580C]"
          />
          <div>
            <div className="text-sm font-semibold">Enable Longitudinal Progress Analytics</div>
            <div className="text-xs text-[#5C616B]">
              Store numeric pose metrics and observation summaries to compare sessions over time.
            </div>
          </div>
        </label>

        <label className="flex items-start gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={allowVideoRetention}
            onChange={(e) => setAllowVideoRetention(e.target.checked)}
            className="mt-1 h-4 w-4 accent-[#EA580C]"
          />
          <div>
            <div className="text-sm font-semibold">Allow Explicit Private Video Upload (Opt-In)</div>
            <div className="text-xs text-[#5C616B]">
              Off by default. Infant recordings additionally require per-infant parental video retention
              consent.
            </div>
          </div>
        </label>

        <button onClick={save} className="mw-btn-primary">
          Save Privacy Preferences
        </button>
      </div>

      <div className="mw-card p-6 space-y-3">
        <h2 className="font-semibold">Retained Private Videos</h2>
        <p className="text-sm text-[#5C616B]">
          Sports videos stored: <strong>{retainedSports}</strong> • Infant videos stored:{" "}
          <strong>{retainedInfant}</strong>
        </p>
        <button onClick={purgeVideos} className="mw-btn-secondary text-red-700 border-red-200 hover:bg-red-50">
          <Trash2 className="w-4 h-4" /> Permanently Delete All Retained Videos
        </button>
      </div>
    </div>
  );
};
