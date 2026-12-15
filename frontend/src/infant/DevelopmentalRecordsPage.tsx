import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Plus } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const DevelopmentalRecordsPage: React.FC = () => {
  const { id } = useParams();
  const [records, setRecords] = useState<any[]>([]);
  const [references, setReferences] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [recordType, setRecordType] = useState("milestone");
  const [domain, setDomain] = useState("gross_motor");
  const [title, setTitle] = useState("");
  const [status, setStatus] = useState("observed");
  const [refSource, setRefSource] = useState("CDC Learn the Signs. Act Early. (2022)");
  const [notes, setNotes] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [recs, refs] = await Promise.all([
        api.get<any[]>(`/infants/development/${id}`),
        api.get<any[]>("/infants/reference-milestones"),
      ]);
      setRecords(recs);
      setReferences(refs);
    } catch (e: any) {
      setError(e?.message || "Failed to load developmental records");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post("/infants/development", {
        infant_id: Number(id),
        record_type: recordType,
        domain,
        title,
        status,
        reference_source: refSource,
        notes,
      });
      setTitle("");
      setNotes("");
      setSuccess("Developmental record added.");
      await load();
    } catch (err: any) {
      setError(err?.message || "Could not save developmental record");
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Developmental Milestones & Observations</h1>
        <p className="text-sm text-[#5C616B]">
          Chronological records using corrected age where preterm, grounded in CDC & WHO reference criteria.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={submit} className="mw-card p-5 space-y-3">
          <h2 className="font-semibold flex items-center gap-2">
            <Plus className="w-4 h-4 text-[#EA580C]" /> Add Record
          </h2>
          <div className="grid sm:grid-cols-2 gap-3">
            <select value={recordType} onChange={(e) => setRecordType(e.target.value)} className="mw-input">
              <option value="milestone">Milestone</option>
              <option value="parent_observation">Parent Observation</option>
              <option value="motor_note">Motor Note</option>
            </select>
            <select value={domain} onChange={(e) => setDomain(e.target.value)} className="mw-input">
              <option value="gross_motor">Gross Motor</option>
              <option value="fine_motor">Fine Motor</option>
              <option value="communication">Communication</option>
              <option value="social">Social</option>
            </select>
          </div>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Milestone or observation title"
            className="mw-input"
          />
          <select value={status} onChange={(e) => setStatus(e.target.value)} className="mw-input">
            <option value="observed">Observed</option>
            <option value="emerging">Emerging</option>
            <option value="not_yet_observed">Not Yet Observed</option>
            <option value="concern_noted">Concern Noted</option>
          </select>
          <input
            value={refSource}
            onChange={(e) => setRefSource(e.target.value)}
            placeholder="Reference criterion source"
            className="mw-input"
          />
          <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Notes..." className="mw-input" />
          <button type="submit" className="mw-btn-primary">Save Record</button>

          <div className="pt-3 border-t border-[#ECEAE4]">
            <div className="text-xs font-semibold mb-2">Quick-Fill Reference Criteria (CDC / WHO)</div>
            <div className="space-y-1.5 max-h-44 overflow-y-auto">
              {references.map((r) => (
                <button
                  key={r.code}
                  type="button"
                  onClick={() => {
                    setTitle(r.title);
                    setDomain(r.domain);
                    setRefSource(r.source);
                  }}
                  className="block w-full text-left text-xs p-2 rounded border border-[#ECEAE4] hover:border-[#EA580C]"
                >
                  <strong>{r.expected_corrected_months}m:</strong> {r.title}
                </button>
              ))}
            </div>
          </div>
        </form>

        <div className="space-y-3">
          <h2 className="font-semibold">Recorded Entries ({records.length})</h2>
          {records.map((r) => (
            <div key={r.id} className="mw-card p-4 space-y-1.5 text-sm">
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <span className="font-semibold">{r.title}</span>
                <div className="flex gap-1.5">
                  <Badge tone={r.source_type === "clinician_entered" ? "dark" : "neutral"}>
                    {r.source_type === "clinician_entered" ? "Clinician" : "Parent"}
                  </Badge>
                  <Badge tone={r.status === "concern_noted" ? "danger" : r.status === "observed" ? "success" : "warning"}>
                    {r.status}
                  </Badge>
                </div>
              </div>
              <p className="text-xs text-[#4B505A]">{r.notes}</p>
              <div className="text-[11px] text-[#7B7F87]">
                {r.recorded_date} • Corrected age: {r.corrected_age_months}m • Source: {r.reference_source}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
