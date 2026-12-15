import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const ReferralsPage: React.FC = () => {
  const { id } = useParams();
  const [referrals, setReferrals] = useState<any[]>([]);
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
        setReferrals(await api.get<any[]>(`/infants/referrals/${infantId}`));
      }
    } catch (e: any) {
      setError(e?.message || "Failed to load referrals");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const updateStatus = async (refId: number, status: string) => {
    const upd = await api.patch<any>(`/infants/referrals/${refId}`, { status });
    setReferrals((prev) => prev.map((r) => (r.id === refId ? upd : r)));
  };

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Specialist Referrals</h1>
        <p className="text-sm text-[#5C616B]">Track paediatric neurology, physiotherapy, and clinical referrals.</p>
      </div>
      {error && <ErrorBanner message={error} />}
      {referrals.length === 0 ? (
        <EmptyState title="No referrals" description="Clinician-created referrals will appear here." />
      ) : (
        <div className="space-y-3">
          {referrals.map((r) => (
            <div key={r.id} className="mw-card p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-bold">{r.specialty}</span>
                  <Badge tone={r.urgency === "urgent" ? "danger" : "coral"}>{r.urgency}</Badge>
                  <Badge tone={r.status === "completed" ? "success" : "warning"}>{r.status}</Badge>
                </div>
                <p className="text-sm text-[#343942] mt-1">{r.reason}</p>
                {r.provider_name && <p className="text-xs text-[#6A6F78] mt-1">Provider: {r.provider_name}</p>}
              </div>
              <select
                value={r.status}
                onChange={(e) => updateStatus(r.id, e.target.value)}
                className="mw-input w-40 text-xs"
              >
                <option value="pending">Pending</option>
                <option value="scheduled">Scheduled</option>
                <option value="completed">Completed</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
