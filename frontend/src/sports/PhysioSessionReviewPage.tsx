import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const PhysioSessionReviewPage: React.FC = () => {
  const { id } = useParams();
  const [session, setSession] = useState<any | null>(null);
  const [reviewStatus, setReviewStatus] = useState("reviewed");
  const [professionalNotes, setProfessionalNotes] = useState("");
  const [userFeedback, setUserFeedback] = useState("");
  const [cuesText, setCuesText] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const s = await api.get<any>(`/sports/sessions/${id}`);
      setSession(s);
    } catch (e: any) {
      setError(e?.message || "Cannot access session");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const submitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post(`/sports/reviews/${id}`, {
        review_status: reviewStatus,
        professional_notes: professionalNotes,
        user_feedback: userFeedback,
        recommended_cues: cuesText
          .split("\n")
          .map((c) => c.trim())
          .filter(Boolean),
      });
      setProfessionalNotes("");
      setUserFeedback("");
      setCuesText("");
      setSuccess("Physiotherapist review saved and athlete notified.");
      await load();
    } catch (err: any) {
      setError(err?.message || "Failed to submit review");
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;
  if (!session) return <ErrorBanner message={error || "Session unavailable"} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold capitalize">
          Physio Review: {session.owner_name} — {session.exercise_slug} #{session.id}
        </h1>
        <p className="text-sm text-[#5C616B]">
          Quality {session.quality_score}% ({session.quality_label}) • {session.camera_view} view
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="space-y-4">
          <div className="mw-card p-5">
            <h2 className="font-semibold mb-2">Supporting Measurements</h2>
            <div className="space-y-2 text-sm">
              {session.metrics.map((m: any) => (
                <div key={m.id} className="flex justify-between border-b border-[#ECEAE4] pb-1.5">
                  <span>{m.label}</span>
                  <strong>{m.is_measurable ? `${m.value} ${m.unit}` : "N/A"}</strong>
                </div>
              ))}
            </div>
          </div>
          <div className="mw-card p-5 space-y-2">
            <h2 className="font-semibold">AI Movement Observations</h2>
            {session.observations.map((o: any) => (
              <div key={o.id} className="rounded border border-[#ECEAE4] p-3 text-xs space-y-1">
                <div className="font-semibold">{o.category} ({o.severity})</div>
                <div>{o.finding}</div>
                <div className="text-[#5C616B]">{o.measured_evidence}</div>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={submitReview} className="mw-card p-5 space-y-4">
          <h2 className="font-semibold">Add Professional Review</h2>
          <div>
            <label className="block text-xs font-semibold mb-1">Review Status</label>
            <select
              value={reviewStatus}
              onChange={(e) => setReviewStatus(e.target.value)}
              className="mw-input"
            >
              <option value="in_review">In Review</option>
              <option value="reviewed">Reviewed</option>
              <option value="follow_up_recommended">Follow-Up Recommended</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Professional Clinical Notes</label>
            <textarea
              required
              rows={3}
              value={professionalNotes}
              onChange={(e) => setProfessionalNotes(e.target.value)}
              className="mw-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">User-Facing Feedback</label>
            <textarea
              required
              rows={3}
              value={userFeedback}
              onChange={(e) => setUserFeedback(e.target.value)}
              className="mw-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Recommended Cues (one per line)</label>
            <textarea
              rows={2}
              value={cuesText}
              onChange={(e) => setCuesText(e.target.value)}
              className="mw-input"
            />
          </div>
          <button type="submit" className="mw-btn-primary">Submit Review</button>

          {session.reviews.length > 0 && (
            <div className="pt-4 border-t border-[#ECEAE4] space-y-2">
              <h3 className="font-semibold text-sm">Review History</h3>
              {session.reviews.map((r: any) => (
                <div key={r.id} className="rounded bg-[#F7F6F3] p-3 text-xs">
                  <div className="flex justify-between">
                    <strong>{r.physio_name}</strong>
                    <Badge>{r.review_status}</Badge>
                  </div>
                  <p className="mt-1">{r.user_feedback}</p>
                </div>
              ))}
            </div>
          )}
        </form>
      </div>
    </div>
  );
};
