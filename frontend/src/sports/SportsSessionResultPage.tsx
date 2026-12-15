import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2, ClipboardCheck, Share2, Target } from "lucide-react";
import { api } from "../api/client";
import { useModule } from "../context/ModuleContext";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const SportsSessionResultPage: React.FC = () => {
  const { id } = useParams();
  const { setContextRefId } = useModule();

  const [session, setSession] = useState<any | null>(null);
  const [physios, setPhysios] = useState<any[]>([]);
  const [selectedPhysio, setSelectedPhysio] = useState<string>("");
  const [shareNote, setShareNote] = useState("");
  const [shareConsent, setShareConsent] = useState(false);

  const [goalTitle, setGoalTitle] = useState("");
  const [goalDesc, setGoalDesc] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [s, p] = await Promise.all([
        api.get<any>(`/sports/sessions/${id}`),
        api.get<any[]>("/users/specialists/physios"),
      ]);
      setSession(s);
      setPhysios(p);
      if (p[0]) setSelectedPhysio(String(p[0].id));
      setContextRefId(s.id);
    } catch (e: any) {
      setError(e?.message || "Failed to load session");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    return () => setContextRefId(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const handleShare = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post(`/sports/sessions/${id}/share`, {
        physio_user_id: Number(selectedPhysio),
        explicit_permission: shareConsent,
        user_note: shareNote || undefined,
      });
      setSuccess("Session shared with selected physiotherapist.");
      await load();
    } catch (err: any) {
      setError(err?.message || "Sharing failed.");
    }
  };

  const handleSaveGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!session) return;
    setError(null);
    setSuccess(null);
    try {
      await api.post("/sports/goals", {
        exercise_slug: session.exercise_slug,
        title: goalTitle,
        target_description: goalDesc,
      });
      setGoalTitle("");
      setGoalDesc("");
      setSuccess("Improvement goal saved.");
    } catch (err: any) {
      setError(err?.message || "Could not save goal.");
    }
  };

  if (loading) return <LoadingSkeleton rows={5} />;
  if (!session) return <ErrorBanner message={error || "Session not found"} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Badge tone={session.status === "completed" ? "success" : "danger"}>
              {session.status === "completed" ? "Analysis Completed" : "Rejected (Low Quality)"}
            </Badge>
            <Badge tone="neutral">Quality: {session.quality_score}% ({session.quality_label})</Badge>
            {session.is_synthetic && <Badge>Synthetic Demo</Badge>}
          </div>
          <h1 className="mt-2 text-2xl font-bold capitalize">
            {session.exercise_slug} Assessment #{session.id}
          </h1>
          <p className="text-xs text-[#6A6F78]">
            {new Date(session.created_at).toLocaleString()} • View: {session.camera_view} •{" "}
            {session.valid_pose_frames}/{session.frames_analyzed} valid frames
            {session.rep_counting_reliable && session.rep_count !== null
              ? ` • ${session.rep_count} repetition(s)`
              : ""}
          </p>
        </div>
        <Link to={`/sports/assess/${session.exercise_slug}`} className="mw-btn-primary">
          Record New Attempt
        </Link>
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      {session.rejection_reason && (
        <ErrorBanner message={`Data Quality Rejection: ${session.rejection_reason}`} />
      )}

      <div className="mw-card p-5">
        <h2 className="font-semibold">Summary & Safety Disclaimer</h2>
        <p className="mt-1.5 text-sm text-[#343942]">{session.summary_text}</p>
      </div>

      {/* Measured Values vs Interpretations */}
      {session.metrics.length > 0 && (
        <div>
          <h2 className="font-semibold mb-3">Supporting Measurements (Distinguished from Interpretation)</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {session.metrics.map((m: any) => (
              <div key={m.id} className="mw-card p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#5C616B]">{m.label}</span>
                  <Badge>Conf {Math.round(m.confidence * 100)}%</Badge>
                </div>
                <div className="mt-2 text-2xl font-bold text-[#181A1F]">
                  {m.is_measurable && m.value !== null ? `${m.value} ${m.unit}` : "Not measurable"}
                </div>
                <p className="mt-2 text-xs text-[#4B505A]">
                  <strong>Interpretation:</strong> {m.interpretation}
                </p>
                {m.reference_note && (
                  <p className="mt-1 text-[11px] text-[#7B7F87]">{m.reference_note}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Explainable Observations */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="mw-card p-5 space-y-3">
          <h2 className="font-semibold">Explainable Movement Observations</h2>
          {session.observations.length === 0 ? (
            <p className="text-sm text-[#6A6F78]">No observations generated for rejected recordings.</p>
          ) : (
            session.observations.map((o: any) => (
              <div key={o.id} className="rounded-lg border border-[#ECEAE4] p-3.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm">{o.category}</span>
                  <Badge tone={o.severity === "attention" ? "danger" : o.severity === "watch" ? "warning" : "success"}>
                    {o.severity}
                  </Badge>
                </div>
                <p className="text-sm font-medium">{o.finding}</p>
                <p className="text-xs text-[#5C616B]"><strong>Measured Evidence:</strong> {o.measured_evidence}</p>
                <p className="text-xs text-[#5C616B]"><strong>Explanation:</strong> {o.explanation}</p>
                <p className="text-xs text-[#C2410C]"><strong>Cue:</strong> {o.correction_cue}</p>
              </div>
            ))
          )}
        </div>

        <div className="space-y-6">
          <div className="mw-card p-5">
            <h2 className="font-semibold mb-2">General Correction Cues</h2>
            <ul className="space-y-2 text-sm">
              {session.correction_cues.map((c: string, i: number) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 text-[#EA580C] shrink-0 mt-0.5" />
                  <span>{c}</span>
                </li>
              ))}
            </ul>
          </div>

          <form onSubmit={handleSaveGoal} className="mw-card p-5 space-y-3">
            <h2 className="font-semibold flex items-center gap-2">
              <Target className="w-4 h-4 text-[#EA580C]" /> Save Improvement Goal
            </h2>
            <input
              required
              value={goalTitle}
              onChange={(e) => setGoalTitle(e.target.value)}
              placeholder="e.g., Keep knees aligned over mid-foot"
              className="mw-input"
            />
            <textarea
              required
              rows={2}
              value={goalDesc}
              onChange={(e) => setGoalDesc(e.target.value)}
              placeholder="Target practice plan..."
              className="mw-input"
            />
            <button type="submit" className="mw-btn-secondary">Save Goal</button>
          </form>
        </div>
      </div>

      {/* Physiotherapist Sharing & Feedback */}
      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={handleShare} className="mw-card p-5 space-y-3">
          <h2 className="font-semibold flex items-center gap-2">
            <Share2 className="w-4 h-4 text-[#EA580C]" /> Share with Sports Physiotherapist
          </h2>
          <select
            value={selectedPhysio}
            onChange={(e) => setSelectedPhysio(e.target.value)}
            className="mw-input"
          >
            {physios.map((p) => (
              <option key={p.id} value={p.id}>
                {p.full_name} ({p.email})
              </option>
            ))}
          </select>
          <textarea
            rows={2}
            value={shareNote}
            onChange={(e) => setShareNote(e.target.value)}
            placeholder="Optional context note for your physiotherapist..."
            className="mw-input"
          />
          <label className="flex items-start gap-2 text-xs cursor-pointer">
            <input
              type="checkbox"
              checked={shareConsent}
              onChange={(e) => setShareConsent(e.target.checked)}
              className="mt-0.5 accent-[#EA580C]"
            />
            <span>I grant explicit permission for the selected physiotherapist to review this session.</span>
          </label>
          <button type="submit" className="mw-btn-dark">Share Session</button>
        </form>

        <div className="mw-card p-5 space-y-3">
          <h2 className="font-semibold flex items-center gap-2">
            <ClipboardCheck className="w-4 h-4 text-[#EA580C]" /> Physiotherapist Reviews
          </h2>
          {session.reviews.length === 0 ? (
            <p className="text-sm text-[#6A6F78]">No physiotherapist reviews recorded yet.</p>
          ) : (
            session.reviews.map((r: any) => (
              <div key={r.id} className="rounded-lg border border-[#ECEAE4] p-3.5 space-y-1.5 text-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{r.physio_name || "Physiotherapist"}</span>
                  <Badge tone="coral">{r.review_status}</Badge>
                </div>
                <p className="text-xs text-[#4B505A]"><strong>User Feedback:</strong> {r.user_feedback}</p>
                <p className="text-xs text-[#6A6F78]"><strong>Clinical Notes:</strong> {r.professional_notes}</p>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
