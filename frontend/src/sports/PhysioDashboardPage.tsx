import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClipboardCheck } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const PhysioDashboardPage: React.FC = () => {
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<any[]>("/sports/reviews/shared-sessions")
      .then(setSessions)
      .catch((e) => setError(e?.message || "Failed to load shared sessions"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ClipboardCheck className="w-6 h-6 text-[#EA580C]" /> Sports Physiotherapist Portal
        </h1>
        <p className="text-sm text-[#5C616B]">
          Only sessions explicitly shared by athletes are accessible here.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      {sessions.length === 0 ? (
        <EmptyState
          title="No shared sessions"
          description="Athletes must grant explicit permission before their movement sessions appear in your review queue."
        />
      ) : (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div key={s.id} className="mw-card p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-bold capitalize">
                    {s.owner_name || `Athlete #${s.user_id}`} — {s.exercise_slug}
                  </span>
                  <Badge tone="coral">Quality {s.quality_score}%</Badge>
                  <Badge tone={s.reviews.length > 0 ? "success" : "warning"}>
                    {s.reviews.length > 0 ? s.reviews[0].review_status : "pending review"}
                  </Badge>
                  {s.is_synthetic && <Badge>Synthetic Demo</Badge>}
                </div>
                <p className="text-xs text-[#5C616B] mt-1">{s.summary_text}</p>
              </div>
              <Link to={`/sports/physio/review/${s.id}`} className="mw-btn-primary text-xs">
                Review Session
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
