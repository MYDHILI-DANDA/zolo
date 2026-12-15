import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Stethoscope } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const ClinicianDashboardPage: React.FC = () => {
  const [infants, setInfants] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<any[]>("/infants")
      .then(setInfants)
      .catch((e) => setError(e?.message || "Failed to load authorized infant list"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Stethoscope className="w-6 h-6 text-[#EA580C]" /> Infant Clinician Dashboard
        </h1>
        <p className="text-sm text-[#5C616B]">
          Only infant profiles explicitly authorized by parents are visible here.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      {infants.length === 0 ? (
        <EmptyState
          title="No authorized infant records"
          description="Parents must explicitly authorize sharing before their infant profile appears in your clinician list."
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {infants.map((inf) => (
            <div key={inf.id} className="mw-card p-5 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="font-bold text-lg">{inf.first_name}</h2>
                <div className="flex gap-1.5">
                  {inf.is_synthetic && <Badge>Synthetic Demo</Badge>}
                  {inf.correction_applied && <Badge tone="coral">Preterm Corrected</Badge>}
                </div>
              </div>
              <p className="text-xs text-[#5C616B]">
                Parent: {inf.parent_name || `User #${inf.parent_user_id}`} • Chronological:{" "}
                {inf.chronological_age_months}m • Corrected: {inf.corrected_age_months}m
              </p>
              <div className="pt-2 flex gap-2">
                <Link to={`/infant/clinician/review/${inf.id}`} className="mw-btn-primary text-xs">
                  Open Clinical Review
                </Link>
                <Link to={`/infant/${inf.id}/history`} className="mw-btn-secondary text-xs">
                  Timeline
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
