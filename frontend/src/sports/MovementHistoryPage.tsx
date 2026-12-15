import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trash2 } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const MovementHistoryPage: React.FC = () => {
  const [sessions, setSessions] = useState<any[]>([]);
  const [filter, setFilter] = useState<string>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const q = filter === "all" ? "" : `?exercise_slug=${filter}`;
      const res = await api.get<any[]>(`/sports/sessions${q}`);
      setSessions(res);
    } catch (e: any) {
      setError(e?.message || "Failed to load history");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  const remove = async (id: number) => {
    await api.delete(`/sports/sessions/${id}`);
    setSessions((prev) => prev.filter((s) => s.id !== id));
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Sports Movement History</h1>
          <p className="text-sm text-[#5C616B]">Chronological log of all saved and rejected exercise assessments.</p>
        </div>
        <div className="flex gap-2">
          {["all", "squat", "lunge", "pushup"].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                filter === f ? "bg-[#181A1F] text-white" : "bg-white border border-[#E5E2DC]"
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {error && <ErrorBanner message={error} />}

      {sessions.length === 0 ? (
        <EmptyState
          title="No sessions found"
          description="Record a movement assessment to build your sports timeline."
          action={<Link to="/sports/assess/squat" className="mw-btn-primary">Start Assessment</Link>}
        />
      ) : (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div key={s.id} className="mw-card p-4 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <Link to={`/sports/sessions/${s.id}`} className="font-bold capitalize hover:text-[#EA580C]">
                    {s.exercise_slug} #{s.id}
                  </Link>
                  <Badge tone={s.status === "completed" ? "success" : "warning"}>{s.status}</Badge>
                  <Badge>Quality {s.quality_score}%</Badge>
                  {s.is_synthetic && <Badge>Synthetic Demo</Badge>}
                </div>
                <p className="text-xs text-[#5C616B] mt-1">{s.summary_text}</p>
                <div className="text-[11px] text-[#7B7F87] mt-1">
                  {new Date(s.created_at).toLocaleString()} • {s.camera_view} view
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Link to={`/sports/sessions/${s.id}`} className="mw-btn-secondary text-xs py-1.5">
                  View Details
                </Link>
                <button
                  onClick={() => remove(s.id)}
                  className="p-2 rounded-lg border border-red-200 text-red-600 hover:bg-red-50"
                  title="Delete session"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
