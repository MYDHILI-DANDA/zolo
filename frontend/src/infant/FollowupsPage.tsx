import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const FollowupsPage: React.FC = () => {
  const { id } = useParams();
  const [followups, setFollowups] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      let infantId = id;
      if (!infantId) {
        const list = await api.get<any[]>("/infants");
        infantId = list[0]?.id ? String(list[0].id) : undefined;
      }
      if (infantId) {
        setFollowups(await api.get<any[]>(`/infants/followups/${infantId}`));
      }
    } catch (e: any) {
      setError(e?.message || "Failed to load follow-ups");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const updateStatus = async (fuId: number, status: string) => {
    const upd = await api.patch<any>(`/infants/followups/${fuId}`, { status });
    setFollowups((prev) => prev.map((f) => (f.id === fuId ? upd : f)));
  };

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Developmental Follow-Ups</h1>
        <p className="text-sm text-[#5C616B]">Scheduled paediatric reviews and milestone check-ins.</p>
      </div>
      {error && <ErrorBanner message={error} />}
      {followups.length === 0 ? (
        <EmptyState title="No follow-ups scheduled" description="Follow-ups assigned by your clinician or yourself appear here." />
      ) : (
        <div className="space-y-3">
          {followups.map((f) => (
            <div key={f.id} className="mw-card p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold">{f.title}</span>
                  <Badge tone={f.status === "completed" ? "success" : "warning"}>{f.status}</Badge>
                </div>
                <div className="text-xs text-[#5C616B] mt-1">Due: {f.due_date}</div>
                {f.instructions && <p className="text-xs text-[#343942] mt-1">{f.instructions}</p>}
              </div>
              <select
                value={f.status}
                onChange={(e) => updateStatus(f.id, e.target.value)}
                className="mw-input w-40 text-xs"
              >
                <option value="scheduled">Scheduled</option>
                <option value="completed">Completed</option>
                <option value="rescheduled">Rescheduled</option>
                <option value="missed">Missed</option>
              </select>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
