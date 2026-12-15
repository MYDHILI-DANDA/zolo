import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, BarChart3, Camera, History, Target } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { MetricCard } from "../components/MetricCard";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const SportsDashboard: React.FC = () => {
  const [sessions, setSessions] = useState<any[]>([]);
  const [exercises, setExercises] = useState<any[]>([]);
  const [goals, setGoals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<any[]>("/sports/sessions"),
      api.get<any[]>("/sports/exercises"),
      api.get<any[]>("/sports/goals"),
    ])
      .then(([s, ex, g]) => {
        setSessions(s);
        setExercises(ex);
        setGoals(g);
      })
      .catch((e) => setError(e?.message || "Failed to load sports dashboard"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={4} />;

  const completed = sessions.filter((s) => s.status === "completed");
  const avgQuality =
    completed.length > 0
      ? Math.round(completed.reduce((a, b) => a + b.quality_score, 0) / completed.length)
      : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Activity className="w-6 h-6 text-[#EA580C]" /> Sports Movement Analysis
          </h1>
          <p className="text-sm text-[#5C616B]">
            Real camera pose tracking, exercise-specific biomechanics, and safe improvement cues.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/sports/exercises" className="mw-btn-secondary">
            Exercise Library
          </Link>
          <Link to="/sports/assess/squat" className="mw-btn-primary">
            <Camera className="w-4 h-4" /> Start Assessment
          </Link>
        </div>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard label="Total Sessions" value={sessions.length} accent />
        <MetricCard label="Completed Analyses" value={completed.length} />
        <MetricCard label="Avg Pose Quality" value={`${avgQuality}%`} />
        <MetricCard label="Active Goals" value={goals.filter((g) => g.status === "active").length} />
      </div>

      <div>
        <h2 className="font-semibold mb-3">Supported Exercises</h2>
        <div className="grid md:grid-cols-3 gap-4">
          {exercises.map((ex) => (
            <div key={ex.slug} className="mw-card p-5 flex flex-col justify-between">
              <div>
                <Badge tone="coral">{ex.category}</Badge>
                <h3 className="mt-2 font-bold text-lg">{ex.name}</h3>
                <p className="mt-1.5 text-xs text-[#5C616B]">{ex.description}</p>
              </div>
              <div className="mt-4 flex gap-2">
                <Link to={`/sports/exercises/${ex.slug}`} className="mw-btn-secondary text-xs py-1.5">
                  Instructions
                </Link>
                <Link to={`/sports/assess/${ex.slug}`} className="mw-btn-primary text-xs py-1.5">
                  Assess <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="mw-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold flex items-center gap-2">
              <History className="w-4 h-4 text-[#EA580C]" /> Recent Assessments
            </h2>
            <Link to="/sports/history" className="text-xs font-semibold text-[#EA580C]">
              All sessions →
            </Link>
          </div>
          {sessions.length === 0 ? (
            <EmptyState
              title="No sessions yet"
              description="Start a Squat, Lunge, or Push-up camera assessment to see real measurements."
            />
          ) : (
            <div className="space-y-2.5">
              {sessions.slice(0, 4).map((s) => (
                <Link
                  key={s.id}
                  to={`/sports/sessions/${s.id}`}
                  className="block rounded-lg border border-[#ECEAE4] p-3 hover:border-[#EA580C] transition"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold capitalize text-sm">{s.exercise_slug}</span>
                    <div className="flex items-center gap-1.5">
                      {s.is_synthetic && <Badge>Synthetic Demo</Badge>}
                      <Badge tone={s.status === "completed" ? "success" : "warning"}>
                        {s.status === "completed" ? `${s.quality_score}%` : "Rejected"}
                      </Badge>
                    </div>
                  </div>
                  <p className="text-xs text-[#5C616B] mt-1 line-clamp-2">{s.summary_text}</p>
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="mw-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold flex items-center gap-2">
              <Target className="w-4 h-4 text-[#EA580C]" /> Improvement Goals
            </h2>
            <Link to="/sports/analytics" className="text-xs font-semibold text-[#EA580C] flex items-center gap-1">
              <BarChart3 className="w-3.5 h-3.5" /> Analytics
            </Link>
          </div>
          {goals.length === 0 ? (
            <p className="text-sm text-[#6A6F78]">
              No improvement goals saved yet. Save goals from any session result or Progress Analytics.
            </p>
          ) : (
            <div className="space-y-2.5">
              {goals.slice(0, 4).map((g) => (
                <div key={g.id} className="rounded-lg border border-[#ECEAE4] p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-sm">{g.title}</span>
                    <Badge tone={g.status === "achieved" ? "success" : "coral"}>{g.status}</Badge>
                  </div>
                  <p className="text-xs text-[#5C616B] mt-1">{g.target_description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
