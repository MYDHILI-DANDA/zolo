import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const ScreeningReportPage: React.FC = () => {
  const { id } = useParams();
  const [flags, setFlags] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get<any[]>(`/infants/screening/${id}`);
      setFlags(res);
    } catch (e: any) {
      setError(e?.message || "Failed to load screening report");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const runScreening = async () => {
    setRunning(true);
    setError(null);
    setMsg(null);
    try {
      const res = await api.post<any[]>(`/infants/screening/${id}/run`);
      setFlags(res);
      setMsg("Longitudinal screening analysis refreshed from all saved records.");
    } catch (e: any) {
      setError(e?.message || "Failed to run screening analysis");
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Early-Risk Screening Support Report</h1>
          <p className="text-sm text-[#5C616B]">
            Transparent longitudinal rules combining birth context, milestones, and multi-session movement trends.
          </p>
        </div>
        <button onClick={runScreening} disabled={running} className="mw-btn-primary">
          <RefreshCw className={`w-4 h-4 ${running ? "animate-spin" : ""}`} />
          {running ? "Running..." : "Re-Run Longitudinal Analysis"}
        </button>
      </div>

      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-xs text-red-900 flex items-start gap-2.5">
        <ShieldAlert className="w-5 h-5 shrink-0 text-red-700 mt-0.5" />
        <div>
          <strong>Important Clinical Safety Guardrail:</strong> This prototype does{" "}
          <strong>not</strong> diagnose cerebral palsy, does <strong>not</strong> calculate CP
          probability percentages, and cannot rule out developmental conditions via camera video.
          Never delay professional paediatric evaluation based on automated screening results.
        </div>
      </div>

      {error && <ErrorBanner message={error} />}
      {msg && <SuccessBanner message={msg} />}

      {flags.length === 0 ? (
        <EmptyState
          title="No screening flags generated yet"
          description="Click Re-Run Longitudinal Analysis once developmental or movement records are logged."
        />
      ) : (
        <div className="space-y-4">
          {flags.map((f) => (
            <div key={f.id} className="mw-card p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-bold text-base">{f.title}</h2>
                <div className="flex gap-1.5">
                  <Badge
                    tone={
                      f.severity === "clinician_review_suggested"
                        ? "danger"
                        : f.severity === "watch"
                        ? "warning"
                        : "neutral"
                    }
                  >
                    {f.severity}
                  </Badge>
                  <Badge>{f.status}</Badge>
                  {f.is_synthetic && <Badge>Synthetic Demo</Badge>}
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4 text-xs">
                <div>
                  <strong>What Was Observed:</strong>
                  <p className="text-[#343942] mt-0.5">{f.what_observed}</p>
                </div>
                <div>
                  <strong>Supporting Evidence:</strong>
                  <p className="text-[#343942] mt-0.5">{f.supporting_evidence}</p>
                </div>
                <div>
                  <strong>Contributing Records & Dates:</strong>
                  <p className="text-[#5C616B] mt-0.5">
                    {f.contributing_records.join(", ")} ({f.contributing_dates.join(", ")})
                  </p>
                </div>
                <div>
                  <strong>Confidence Note:</strong>
                  <p className="text-[#5C616B] mt-0.5">{f.confidence_note}</p>
                </div>
                <div>
                  <strong>Data-Quality Limitations:</strong>
                  <p className="text-[#9A3412] mt-0.5">{f.data_quality_limitations}</p>
                </div>
                <div>
                  <strong>Why Professional Review May Be Appropriate:</strong>
                  <p className="text-[#343942] mt-0.5">{f.why_review_appropriate}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
