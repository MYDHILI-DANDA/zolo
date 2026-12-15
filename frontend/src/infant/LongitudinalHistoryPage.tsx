import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

interface TimelineEntry {
  date: string;
  kind: string;
  source: string;
  title: string;
  detail: string;
}

export const LongitudinalHistoryPage: React.FC = () => {
  const { id } = useParams();
  const [entries, setEntries] = useState<TimelineEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<any[]>(`/infants/development/${id}`),
      api.get<any[]>(`/infants/growth/${id}`),
      api.get<any[]>(`/infants/movement/${id}`),
      api.get<any[]>(`/infants/clinical/${id}`),
    ])
      .then(([devs, growth, movs, clins]) => {
        const list: TimelineEntry[] = [
          ...devs.map((d) => ({
            date: d.recorded_date,
            kind: "Developmental Record",
            source: d.source_type === "clinician_entered" ? "Clinician" : "Parent",
            title: d.title,
            detail: `${d.status} • Corrected age ${d.corrected_age_months}m • ${d.notes}`,
          })),
          ...growth.map((g) => ({
            date: g.measured_date,
            kind: "Growth Check",
            source: "Parent/Clinic",
            title: `W: ${g.weight_kg ?? "--"} kg | L: ${g.length_cm ?? "--"} cm | HC: ${g.head_circumference_cm ?? "--"} cm`,
            detail: g.notes || "",
          })),
          ...movs.map((m) => ({
            date: m.created_at.slice(0, 10),
            kind: "Movement Camera",
            source: "AI Observation",
            title: `Session #${m.id} (${m.suitability_status}, quality ${m.quality_score}%)`,
            detail: m.summary_text,
          })),
          ...clins.map((c) => ({
            date: c.created_at.slice(0, 10),
            kind: "Clinical Assessment",
            source: "Clinician Conclusion",
            title: `${c.assessment_type} (${c.review_status})`,
            detail: c.clinician_conclusion,
          })),
        ];
        list.sort((a, b) => b.date.localeCompare(a.date));
        setEntries(list);
      })
      .catch((e) => setError(e?.message || "Failed to load timeline"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Longitudinal Developmental History</h1>
        <p className="text-sm text-[#5C616B]">
          Clearly separates parent-entered entries, AI observations, and clinician conclusions.
        </p>
      </div>
      {error && <ErrorBanner message={error} />}
      {entries.length === 0 ? (
        <EmptyState title="Timeline is empty" description="Records will appear chronologically here." />
      ) : (
        <div className="space-y-3">
          {entries.map((e, idx) => (
            <div key={idx} className="mw-card p-4 flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs font-mono text-[#6A6F78]">{e.date}</span>
                  <Badge tone={e.source === "Clinician Conclusion" ? "dark" : e.source === "AI Observation" ? "coral" : "neutral"}>
                    {e.source}
                  </Badge>
                  <Badge>{e.kind}</Badge>
                </div>
                <div className="mt-1 font-semibold text-sm">{e.title}</div>
                <p className="text-xs text-[#4B505A] mt-0.5">{e.detail}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
