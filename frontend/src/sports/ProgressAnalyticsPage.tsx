import React, { useEffect, useState } from "react";
import { api } from "../api/client";
import { SportsProgressChart } from "../charts/SportsProgressChart";
import { Badge } from "../components/Badge";
import { MetricCard } from "../components/MetricCard";
import { ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const ProgressAnalyticsPage: React.FC = () => {
  const [summary, setSummary] = useState<any | null>(null);
  const [goals, setGoals] = useState<any[]>([]);
  const [exercise, setExercise] = useState<"squat" | "lunge" | "pushup">("squat");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const [s, g] = await Promise.all([
        api.get<any>("/sports/progress/summary"),
        api.get<any[]>("/sports/goals"),
      ]);
      setSummary(s);
      setGoals(g);
    } catch (e: any) {
      setError(e?.message || "Failed to load analytics");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleGoal = async (goal: any) => {
    const next = goal.status === "achieved" ? "active" : "achieved";
    const updated = await api.patch<any>(`/sports/goals/${goal.id}`, { status: next });
    setGoals((prev) => prev.map((g) => (g.id === goal.id ? updated : g)));
  };

  if (loading) return <LoadingSkeleton rows={4} />;
  if (error || !summary) return <ErrorBanner message={error || "Analytics unavailable"} />;

  const chartMetricMap = {
    squat: { key: "knee_ankle_width_ratio", label: "Knee-to-Ankle Width Ratio" },
    lunge: { key: "lunge_min_knee_angle_deg", label: "Peak Lunge Knee Flexion (deg)" },
    pushup: { key: "pushup_body_line_deg", label: "Shoulder-Hip-Ankle Alignment (deg)" },
  };
  const activeSeries = summary.series_by_exercise?.[exercise] || [];
  const activeComparison = summary.previous_vs_current?.[exercise];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Sports Progress Analytics</h1>
          <p className="text-sm text-[#5C616B]">
            Exercise-specific trends using compatible stored measurements only.
          </p>
        </div>
        <div className="flex gap-2">
          {(["squat", "lunge", "pushup"] as const).map((ex) => (
            <button
              key={ex}
              onClick={() => setExercise(ex)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                exercise === ex ? "bg-[#EA580C] text-white" : "bg-white border border-[#E5E2DC]"
              }`}
            >
              {ex}
            </button>
          ))}
        </div>
      </div>

      <div className="grid sm:grid-cols-3 gap-4">
        <MetricCard label="Total Attempts" value={summary.total_sessions} accent />
        <MetricCard label="Completed Assessments" value={summary.completed_sessions} />
        <MetricCard label="Rejected (Low Quality)" value={summary.rejected_sessions} />
      </div>

      <div className="mw-card p-6">
        <h2 className="font-semibold capitalize mb-3">
          {exercise} Trend: {chartMetricMap[exercise].label}
        </h2>
        <SportsProgressChart
          data={activeSeries}
          metricKey={chartMetricMap[exercise].key}
          metricLabel={chartMetricMap[exercise].label}
        />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="mw-card p-5">
          <h2 className="font-semibold mb-3 capitalize">Previous vs. Current ({exercise})</h2>
          {!activeComparison ? (
            <p className="text-sm text-[#6A6F78]">
              Complete at least 2 {exercise} sessions to compare previous vs. current metrics.
            </p>
          ) : (
            <div className="space-y-2.5">
              {activeComparison.metric_deltas.map((d: any) => (
                <div key={d.metric_key} className="flex items-center justify-between border-b border-[#ECEAE4] pb-2 text-sm">
                  <span>{d.label}</span>
                  <div className="text-right">
                    <span className="text-xs text-[#6A6F78] mr-2">
                      {d.previous} → <strong>{d.current}</strong> {d.unit}
                    </span>
                    <Badge tone={d.delta >= 0 ? "coral" : "neutral"}>
                      {d.delta >= 0 ? `+${d.delta}` : d.delta}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="mw-card p-5">
          <h2 className="font-semibold mb-3">Repeated Observation Tracking</h2>
          {summary.repeated_observations.length === 0 ? (
            <p className="text-sm text-[#6A6F78]">No repeated flagged observations across sessions.</p>
          ) : (
            <div className="space-y-2">
              {summary.repeated_observations.map((item: any) => (
                <div key={item.label} className="flex items-center justify-between text-sm border-b border-[#ECEAE4] pb-2">
                  <span>{item.label}</span>
                  <Badge tone="warning">{item.count}x</Badge>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="mw-card p-5">
        <h2 className="font-semibold mb-3">Saved Improvement Goals</h2>
        {goals.length === 0 ? (
          <p className="text-sm text-[#6A6F78]">No goals saved yet.</p>
        ) : (
          <div className="grid sm:grid-cols-2 gap-3">
            {goals.map((g) => (
              <div key={g.id} className="rounded-lg border border-[#ECEAE4] p-3 flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold text-sm">{g.title}</div>
                  <div className="text-xs text-[#5C616B] mt-1">{g.target_description}</div>
                </div>
                <button onClick={() => toggleGoal(g)} className="mw-btn-secondary py-1 px-2.5 text-xs shrink-0">
                  {g.status === "achieved" ? "Achieved" : "Mark Achieved"}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
