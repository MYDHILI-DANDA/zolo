import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  Baby,
  CalendarClock,
  Camera,
  ClipboardList,
  FileCheck,
  LineChart,
  Plus,
  Send,
  ShieldCheck,
} from "lucide-react";
import { api } from "../api/client";
import { useModule } from "../context/ModuleContext";
import { Badge } from "../components/Badge";
import { MetricCard } from "../components/MetricCard";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const ParentDashboardPage: React.FC = () => {
  const { setContextRefId } = useModule();
  const [infants, setInfants] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [flags, setFlags] = useState<any[]>([]);
  const [clinical, setClinical] = useState<any[]>([]);
  const [followups, setFollowups] = useState<any[]>([]);
  const [referrals, setReferrals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<any[]>("/infants")
      .then((list) => {
        setInfants(list);
        if (list[0]) {
          setSelectedId(list[0].id);
          setContextRefId(list[0].id);
        }
      })
      .catch((e) => setError(e?.message || "Failed to load infant profiles"))
      .finally(() => setLoading(false));
    return () => setContextRefId(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setContextRefId(selectedId);
    Promise.all([
      api.get<any[]>(`/infants/screening/${selectedId}`),
      api.get<any[]>(`/infants/clinical/${selectedId}`),
      api.get<any[]>(`/infants/followups/${selectedId}`),
      api.get<any[]>(`/infants/referrals/${selectedId}`),
    ])
      .then(([fl, cl, fu, rf]) => {
        setFlags(fl);
        setClinical(cl);
        setFollowups(fu);
        setReferrals(rf);
      })
      .catch(() => {});
  }, [selectedId, setContextRefId]);

  if (loading) return <LoadingSkeleton rows={4} />;

  const activeInfant = infants.find((i) => i.id === selectedId);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Baby className="w-6 h-6 text-[#EA580C]" /> Infant Development Monitoring
          </h1>
          <p className="text-sm text-[#5C616B]">
            Clinician-supervised early-risk screening support. Never diagnoses or rules out cerebral palsy.
          </p>
        </div>
        <Link to="/infant/profiles" className="mw-btn-primary">
          <Plus className="w-4 h-4" /> Manage / Add Infant Profile
        </Link>
      </div>

      {error && <ErrorBanner message={error} />}

      {infants.length === 0 ? (
        <EmptyState
          title="No infant profiles yet"
          description="Create an authorized infant profile to track milestones, growth, and movement observations."
          action={<Link to="/infant/profiles" className="mw-btn-primary">Create Infant Profile</Link>}
        />
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-2">
            {infants.map((inf) => (
              <button
                key={inf.id}
                onClick={() => setSelectedId(inf.id)}
                className={`px-3.5 py-2 rounded-lg text-sm font-medium transition ${
                  selectedId === inf.id
                    ? "bg-[#181A1F] text-white"
                    : "bg-white border border-[#E5E2DC] text-[#343942]"
                }`}
              >
                {inf.first_name}
              </button>
            ))}
          </div>

          {activeInfant && (
            <>
              <div className="mw-card p-5 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h2 className="text-lg font-bold">{activeInfant.first_name}</h2>
                    {activeInfant.is_synthetic && <Badge>Synthetic Demo</Badge>}
                    {activeInfant.correction_applied && (
                      <Badge tone="coral">Preterm Corrected Age Active</Badge>
                    )}
                  </div>
                  <p className="text-sm text-[#5C616B] mt-1">
                    DOB: {activeInfant.date_of_birth} • Chronological:{" "}
                    <strong>{activeInfant.chronological_age_months} mo</strong> • Corrected:{" "}
                    <strong>{activeInfant.corrected_age_months} mo</strong>
                    {activeInfant.gestational_age_weeks
                      ? ` • GA ${activeInfant.gestational_age_weeks}w${activeInfant.gestational_age_days || 0}d`
                      : ""}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to={`/infant/${activeInfant.id}/camera`} className="mw-btn-primary text-xs">
                    <Camera className="w-3.5 h-3.5" /> Movement Camera
                  </Link>
                  <Link to={`/infant/${activeInfant.id}/consent`} className="mw-btn-secondary text-xs">
                    <ShieldCheck className="w-3.5 h-3.5" /> Consents & Sharing
                  </Link>
                </div>
              </div>

              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <MetricCard label="Screening Flags" value={flags.length} accent />
                <MetricCard label="Clinician Notes" value={clinical.length} />
                <MetricCard label="Referrals" value={referrals.length} />
                <MetricCard
                  label="Open Follow-Ups"
                  value={followups.filter((f) => f.status === "scheduled").length}
                />
              </div>

              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <Link to={`/infant/${activeInfant.id}/development`} className="mw-card p-4 hover:border-[#EA580C] transition">
                  <ClipboardList className="w-5 h-5 text-[#EA580C]" />
                  <div className="mt-2 font-semibold">Developmental Records</div>
                  <p className="text-xs text-[#5C616B] mt-1">CDC/WHO milestones and parent observations.</p>
                </Link>
                <Link to={`/infant/${activeInfant.id}/growth`} className="mw-card p-4 hover:border-[#EA580C] transition">
                  <LineChart className="w-5 h-5 text-[#EA580C]" />
                  <div className="mt-2 font-semibold">Growth Tracking</div>
                  <p className="text-xs text-[#5C616B] mt-1">Weight, length, and head circumference charts.</p>
                </Link>
                <Link to={`/infant/${activeInfant.id}/observations`} className="mw-card p-4 hover:border-[#EA580C] transition">
                  <Activity className="w-5 h-5 text-[#EA580C]" />
                  <div className="mt-2 font-semibold">Movement Observations</div>
                  <p className="text-xs text-[#5C616B] mt-1">Camera session quality & limb tracking notes.</p>
                </Link>
                <Link to={`/infant/${activeInfant.id}/screening`} className="mw-card p-4 hover:border-[#EA580C] transition">
                  <AlertTriangle className="w-5 h-5 text-[#EA580C]" />
                  <div className="mt-2 font-semibold">Early-Risk Screening Report</div>
                  <p className="text-xs text-[#5C616B] mt-1">Explainable longitudinal flags & limitations.</p>
                </Link>
                <Link to={`/infant/${activeInfant.id}/history`} className="mw-card p-4 hover:border-[#EA580C] transition">
                  <FileCheck className="w-5 h-5 text-[#EA580C]" />
                  <div className="mt-2 font-semibold">Longitudinal Timeline</div>
                  <p className="text-xs text-[#5C616B] mt-1">Unified chronological clinical & parent timeline.</p>
                </Link>
                <Link to={`/infant/${activeInfant.id}/referrals`} className="mw-card p-4 hover:border-[#EA580C] transition">
                  <Send className="w-5 h-5 text-[#EA580C]" />
                  <div className="mt-2 font-semibold">Referrals & Follow-ups</div>
                  <p className="text-xs text-[#5C616B] mt-1">Track specialist referrals & scheduled visits.</p>
                </Link>
              </div>

              <div className="grid lg:grid-cols-2 gap-6">
                <div className="mw-card p-5 space-y-3">
                  <h3 className="font-semibold">Latest Clinician Feedback</h3>
                  {clinical.length === 0 ? (
                    <p className="text-sm text-[#6A6F78]">No clinician assessments recorded yet.</p>
                  ) : (
                    clinical.slice(0, 2).map((c) => (
                      <div key={c.id} className="rounded-lg border border-[#ECEAE4] p-3 text-sm space-y-1">
                        <div className="flex justify-between">
                          <strong>{c.clinician_name || "Infant Clinician"}</strong>
                          <Badge tone="coral">{c.review_status}</Badge>
                        </div>
                        <p className="text-xs text-[#343942]">{c.parent_summary}</p>
                      </div>
                    ))
                  )}
                </div>

                <div className="mw-card p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold flex items-center gap-2">
                      <CalendarClock className="w-4 h-4 text-[#EA580C]" /> Upcoming Follow-Ups
                    </h3>
                    <Link to={`/infant/${activeInfant.id}/followups`} className="text-xs font-semibold text-[#EA580C]">
                      Manage →
                    </Link>
                  </div>
                  {followups.length === 0 ? (
                    <p className="text-sm text-[#6A6F78]">No follow-ups scheduled.</p>
                  ) : (
                    followups.slice(0, 3).map((f) => (
                      <div key={f.id} className="rounded-lg border border-[#ECEAE4] p-3 text-xs flex justify-between items-center">
                        <div>
                          <div className="font-semibold text-sm">{f.title}</div>
                          <div className="text-[#5C616B]">Due: {f.due_date}</div>
                        </div>
                        <Badge tone={f.status === "completed" ? "success" : "warning"}>{f.status}</Badge>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
};
