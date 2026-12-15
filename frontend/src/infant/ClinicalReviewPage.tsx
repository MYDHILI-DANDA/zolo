import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { useModule } from "../context/ModuleContext";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const ClinicalReviewPage: React.FC = () => {
  const { id } = useParams();
  const { setContextRefId } = useModule();

  const [infant, setInfant] = useState<any | null>(null);
  const [devs, setDevs] = useState<any[]>([]);
  const [movs, setMovs] = useState<any[]>([]);
  const [flags, setFlags] = useState<any[]>([]);
  const [clinical, setClinical] = useState<any[]>([]);

  const [reviewStatus, setReviewStatus] = useState("reviewed");
  const [clinicalNotes, setClinicalNotes] = useState("");
  const [clinicianConclusion, setClinicianConclusion] = useState("");
  const [parentSummary, setParentSummary] = useState("");

  const [refSpecialty, setRefSpecialty] = useState("Early Intervention Physiotherapy");
  const [refUrgency, setRefUrgency] = useState("routine");
  const [refReason, setRefReason] = useState("");

  const [fuTitle, setFuTitle] = useState("");
  const [fuDate, setFuDate] = useState("");
  const [fuInstr, setFuInstr] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [inf, dv, mv, fl, cl] = await Promise.all([
        api.get<any>(`/infants/${id}`),
        api.get<any[]>(`/infants/development/${id}`),
        api.get<any[]>(`/infants/movement/${id}`),
        api.get<any[]>(`/infants/screening/${id}`),
        api.get<any[]>(`/infants/clinical/${id}`),
      ]);
      setInfant(inf);
      setDevs(dv);
      setMovs(mv);
      setFlags(fl);
      setClinical(cl);
      setContextRefId(inf.id);
    } catch (e: any) {
      setError(e?.message || "Failed to load clinical review record");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    return () => setContextRefId(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const submitAssessment = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post("/infants/clinical", {
        infant_id: Number(id),
        review_status: reviewStatus,
        clinical_notes: clinicalNotes,
        clinician_conclusion: clinicianConclusion,
        parent_summary: parentSummary,
      });
      setClinicalNotes("");
      setClinicianConclusion("");
      setParentSummary("");
      setSuccess("Clinician assessment saved and parent notified.");
      await load();
    } catch (err: any) {
      setError(err?.message || "Failed to save clinical assessment.");
    }
  };

  const submitReferral = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post("/infants/referrals", {
        infant_id: Number(id),
        specialty: refSpecialty,
        urgency: refUrgency,
        reason: refReason,
      });
      setRefReason("");
      setSuccess("Referral created and parent notified.");
    } catch (err: any) {
      setError(err?.message || "Failed to create referral.");
    }
  };

  const submitFollowup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post("/infants/followups", {
        infant_id: Number(id),
        title: fuTitle,
        due_date: fuDate,
        instructions: fuInstr,
      });
      setFuTitle("");
      setFuDate("");
      setFuInstr("");
      setSuccess("Follow-up scheduled.");
    } catch (err: any) {
      setError(err?.message || "Failed to schedule follow-up.");
    }
  };

  if (loading) return <LoadingSkeleton rows={5} />;
  if (!infant) return <ErrorBanner message={error || "Infant record unavailable"} />;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <Badge tone="dark">Clinician Review Workspace</Badge>
          {infant.is_synthetic && <Badge>Synthetic Demo</Badge>}
        </div>
        <h1 className="mt-1.5 text-2xl font-bold">{infant.first_name} — Clinical Review</h1>
        <p className="text-sm text-[#5C616B]">
          DOB: {infant.date_of_birth} • Corrected Age: {infant.corrected_age_months}m • Chronological:{" "}
          {infant.chronological_age_months}m
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      {/* Clear separation of data provenance */}
      <div className="grid lg:grid-cols-3 gap-4">
        <div className="mw-card p-4 space-y-2">
          <Badge tone="neutral">1. Parent-Entered Records ({devs.length})</Badge>
          {devs.slice(0, 4).map((d) => (
            <div key={d.id} className="text-xs border-b border-[#ECEAE4] pb-1.5">
              <strong>{d.title}</strong> — {d.status} ({d.recorded_date})
            </div>
          ))}
        </div>
        <div className="mw-card p-4 space-y-2">
          <Badge tone="coral">2. AI Movement & Screening Flags ({flags.length})</Badge>
          {flags.slice(0, 3).map((f) => (
            <div key={f.id} className="text-xs border-b border-[#ECEAE4] pb-1.5">
              <strong>{f.title}</strong> ({f.severity})
            </div>
          ))}
          <div className="text-xs text-[#5C616B]">Movement sessions: {movs.length}</div>
        </div>
        <div className="mw-card p-4 space-y-2">
          <Badge tone="dark">3. Clinician Conclusions ({clinical.length})</Badge>
          {clinical.slice(0, 3).map((c) => (
            <div key={c.id} className="text-xs border-b border-[#ECEAE4] pb-1.5">
              <strong>{c.review_status}:</strong> {c.clinician_conclusion}
            </div>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={submitAssessment} className="mw-card p-5 space-y-3">
          <h2 className="font-semibold">Record Clinical Assessment</h2>
          <select value={reviewStatus} onChange={(e) => setReviewStatus(e.target.value)} className="mw-input">
            <option value="in_review">In Review</option>
            <option value="reviewed">Reviewed</option>
            <option value="follow_up_scheduled">Follow-Up Scheduled</option>
          </select>
          <textarea
            required
            rows={3}
            value={clinicalNotes}
            onChange={(e) => setClinicalNotes(e.target.value)}
            placeholder="Clinical examination / chart review notes..."
            className="mw-input"
          />
          <textarea
            required
            rows={2}
            value={clinicianConclusion}
            onChange={(e) => setClinicianConclusion(e.target.value)}
            placeholder="Clinician conclusion..."
            className="mw-input"
          />
          <textarea
            required
            rows={2}
            value={parentSummary}
            onChange={(e) => setParentSummary(e.target.value)}
            placeholder="Parent-friendly feedback summary..."
            className="mw-input"
          />
          <button type="submit" className="mw-btn-primary">Save Clinical Assessment</button>
        </form>

        <div className="space-y-6">
          <form onSubmit={submitReferral} className="mw-card p-5 space-y-3">
            <h2 className="font-semibold">Create Specialist Referral</h2>
            <div className="grid sm:grid-cols-2 gap-3">
              <input value={refSpecialty} onChange={(e) => setRefSpecialty(e.target.value)} className="mw-input" />
              <select value={refUrgency} onChange={(e) => setRefUrgency(e.target.value)} className="mw-input">
                <option value="routine">Routine</option>
                <option value="priority">Priority</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
            <textarea
              required
              rows={2}
              value={refReason}
              onChange={(e) => setRefReason(e.target.value)}
              placeholder="Clinical reason for referral..."
              className="mw-input"
            />
            <button type="submit" className="mw-btn-dark">Create Referral</button>
          </form>

          <form onSubmit={submitFollowup} className="mw-card p-5 space-y-3">
            <h2 className="font-semibold">Schedule Follow-Up</h2>
            <input
              required
              value={fuTitle}
              onChange={(e) => setFuTitle(e.target.value)}
              placeholder="Follow-up title"
              className="mw-input"
            />
            <input type="date" required value={fuDate} onChange={(e) => setFuDate(e.target.value)} className="mw-input" />
            <input
              value={fuInstr}
              onChange={(e) => setFuInstr(e.target.value)}
              placeholder="Parent instructions"
              className="mw-input"
            />
            <button type="submit" className="mw-btn-secondary">Schedule Follow-Up</button>
          </form>
        </div>
      </div>
    </div>
  );
};
