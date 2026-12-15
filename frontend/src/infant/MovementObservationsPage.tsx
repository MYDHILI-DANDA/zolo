import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Camera, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const MovementObservationsPage: React.FC = () => {
  const { id } = useParams();
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get<any[]>(`/infants/movement/${id}`);
      setSessions(res);
    } catch (e: any) {
      setError(e?.message || "Failed to load movement observations");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const deleteVideo = async (sessionId: number) => {
    await api.delete(`/infants/movement/sessions/${sessionId}/video`);
    await load();
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Infant Movement Observations</h1>
          <p className="text-sm text-[#5C616B]">
            Suitability-gated 2D limb observations. Inconclusive clips never rule out clinical concerns.
          </p>
        </div>
        <Link to={`/infant/${id}/camera`} className="mw-btn-primary text-xs">
          <Camera className="w-4 h-4" /> New Recording
        </Link>
      </div>

      {error && <ErrorBanner message={error} />}

      {sessions.length === 0 ? (
        <EmptyState
          title="No movement recordings yet"
          description="Use the Infant Camera Studio to capture awake spontaneous movement."
        />
      ) : (
        <div className="space-y-4">
          {sessions.map((s) => (
            <div key={s.id} className="mw-card p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-bold">Session #{s.id}</span>
                  <Badge tone={s.suitability_status === "reliable_partial" ? "success" : "warning"}>
                    {s.suitability_status}
                  </Badge>
                  <Badge>Quality {s.quality_score}%</Badge>
                  {s.is_synthetic && <Badge>Synthetic Demo</Badge>}
                </div>
                <span className="text-xs text-[#6A6F78]">
                  {new Date(s.created_at).toLocaleString()} • {s.posture_context}
                </span>
              </div>

              <div className="text-xs text-[#5C616B]">
                Model: <strong>{s.pose_model_used}</strong> ({s.reliable_frames}/{s.frames_analyzed} reliable frames)
              </div>

              {s.inconclusive_reason && (
                <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
                  <strong>Inconclusive Notice:</strong> {s.inconclusive_reason}
                </div>
              )}

              <p className="text-sm text-[#343942]">{s.summary_text}</p>

              {s.observations.length > 0 && (
                <div className="grid sm:grid-cols-2 gap-3">
                  {s.observations.map((o: any) => (
                    <div key={o.id} className="rounded-lg border border-[#ECEAE4] p-3 text-xs space-y-1">
                      <div className="font-semibold uppercase text-[#EA580C]">{o.domain}</div>
                      <div className="text-sm font-medium text-[#181A1F]">{o.observation_text}</div>
                      <div className="text-[#5C616B]">{o.confidence_note}</div>
                      <div className="text-[#7B7F87] italic">{o.limitation_note}</div>
                    </div>
                  ))}
                </div>
              )}

              {s.video_retained && (
                <div className="flex items-center justify-between pt-2 border-t border-[#ECEAE4] text-xs">
                  <span>Private video copy is currently retained.</span>
                  <button onClick={() => deleteVideo(s.id)} className="text-red-700 font-semibold flex items-center gap-1">
                    <Trash2 className="w-3.5 h-3.5" /> Delete Retained Video
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
