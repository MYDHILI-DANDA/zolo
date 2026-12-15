import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { ShieldCheck, UserCheck } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const ConsentManagementPage: React.FC = () => {
  const { id } = useParams();
  const [consents, setConsents] = useState<any[]>([]);
  const [clinicians, setClinicians] = useState<any[]>([]);
  const [shares, setShares] = useState<any[]>([]);
  const [selectedClinician, setSelectedClinician] = useState("");
  const [includeVideos, setIncludeVideos] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const [c, cl, sh] = await Promise.all([
        api.get<any[]>(`/infants/${id}/consents`),
        api.get<any[]>("/users/specialists/infant-clinicians"),
        api.get<any[]>(`/infants/${id}/shares`),
      ]);
      setConsents(c);
      setClinicians(cl);
      setShares(sh);
      if (cl[0]) setSelectedClinician(String(cl[0].id));
    } catch (e: any) {
      setError(e?.message || "Failed to load consents");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const toggleConsent = async (consentType: string, nextVal: boolean) => {
    setError(null);
    setSuccess(null);
    try {
      const updated = await api.put<any>(`/infants/${id}/consents`, {
        consent_type: consentType,
        granted: nextVal,
      });
      setConsents((prev) => prev.map((c) => (c.consent_type === consentType ? updated : c)));
      setSuccess(`Updated '${consentType}' consent.`);
    } catch (e: any) {
      setError(e?.message || "Could not update consent");
    }
  };

  const shareClinician = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.post(`/infants/${id}/share`, {
        clinician_user_id: Number(selectedClinician),
        include_videos: includeVideos,
      });
      setSuccess("Clinician authorized.");
      await load();
    } catch (e: any) {
      setError(e?.message || "Failed to authorize clinician");
    }
  };

  const revokeShare = async (clinId: number) => {
    await api.delete(`/infants/${id}/share/${clinId}`);
    setSuccess("Clinician authorization revoked.");
    await load();
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ShieldCheck className="w-6 h-6 text-[#EA580C]" /> Parental Consent & Clinician Sharing
        </h1>
        <p className="text-sm text-[#5C616B]">
          Infant recordings and clinician access are strictly controlled by your explicit consent.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="mw-card p-6 space-y-4">
        <h2 className="font-semibold">Consent Controls</h2>
        {consents.map((c) => (
          <div key={c.id} className="flex flex-wrap items-center justify-between gap-4 border-b border-[#ECEAE4] pb-3">
            <div>
              <div className="font-semibold text-sm capitalize">{c.consent_type.replace("_", " ")}</div>
              <div className="text-xs text-[#5C616B]">
                Status: {c.granted ? "Granted" : "Not Granted"} • Policy {c.consent_text_version}
              </div>
            </div>
            <button
              onClick={() => toggleConsent(c.consent_type, !c.granted)}
              className={c.granted ? "mw-btn-secondary text-xs" : "mw-btn-primary text-xs"}
            >
              {c.granted ? "Revoke Consent" : "Grant Consent"}
            </button>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={shareClinician} className="mw-card p-5 space-y-3">
          <h2 className="font-semibold flex items-center gap-2">
            <UserCheck className="w-4 h-4 text-[#EA580C]" /> Authorize Infant Clinician
          </h2>
          <select
            value={selectedClinician}
            onChange={(e) => setSelectedClinician(e.target.value)}
            className="mw-input"
          >
            {clinicians.map((cl) => (
              <option key={cl.id} value={cl.id}>
                {cl.full_name} ({cl.email})
              </option>
            ))}
          </select>
          <label className="flex items-start gap-2 text-xs cursor-pointer">
            <input
              type="checkbox"
              checked={includeVideos}
              onChange={(e) => setIncludeVideos(e.target.checked)}
              className="mt-0.5 accent-[#EA580C]"
            />
            <span>Allow clinician to view privately retained videos (if any).</span>
          </label>
          <button type="submit" className="mw-btn-primary">Authorize Clinician</button>
        </form>

        <div className="mw-card p-5 space-y-3">
          <h2 className="font-semibold">Authorized Clinicians</h2>
          {shares.length === 0 ? (
            <p className="text-sm text-[#6A6F78]">No clinicians authorized yet.</p>
          ) : (
            shares.map((s) => (
              <div key={s.id} className="rounded border border-[#ECEAE4] p-3 flex items-center justify-between text-xs">
                <div>
                  <div className="font-semibold text-sm">{s.clinician_name || s.clinician_email}</div>
                  <div className="text-[#5C616B]">
                    Videos: {s.include_videos ? "Allowed" : "Metadata/Flags only"} •{" "}
                    <Badge tone={s.is_revoked ? "danger" : "success"}>
                      {s.is_revoked ? "Revoked" : "Active"}
                    </Badge>
                  </div>
                </div>
                {!s.is_revoked && (
                  <button onClick={() => revokeShare(s.clinician_user_id)} className="mw-btn-secondary py-1 px-2.5">
                    Revoke
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
