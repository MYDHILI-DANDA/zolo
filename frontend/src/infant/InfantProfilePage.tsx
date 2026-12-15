import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Plus, Save } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const InfantProfilePage: React.FC = () => {
  const { id } = useParams();
  const [infants, setInfants] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [firstName, setFirstName] = useState("");
  const [dob, setDob] = useState("");
  const [sex, setSex] = useState("unspecified");
  const [gaWeeks, setGaWeeks] = useState("");
  const [gaDays, setGaDays] = useState("0");
  const [birthWeight, setBirthWeight] = useState("");
  const [birthNotes, setBirthNotes] = useState("");

  const [editingId, setEditingId] = useState<number | null>(id ? Number(id) : null);

  const load = async () => {
    setLoading(true);
    try {
      const list = await api.get<any[]>("/infants");
      setInfants(list);
      if (id) {
        const found = list.find((x) => x.id === Number(id));
        if (found) populateForm(found);
      }
    } catch (e: any) {
      setError(e?.message || "Failed to load infant profiles");
    } finally {
      setLoading(false);
    }
  };

  const populateForm = (inf: any) => {
    setEditingId(inf.id);
    setFirstName(inf.first_name || "");
    setDob(inf.date_of_birth || "");
    setSex(inf.sex || "unspecified");
    setGaWeeks(inf.gestational_age_weeks ? String(inf.gestational_age_weeks) : "");
    setGaDays(inf.gestational_age_days !== null ? String(inf.gestational_age_days) : "0");
    setBirthWeight(inf.birth_weight_grams ? String(inf.birth_weight_grams) : "");
    setBirthNotes(inf.birth_history_notes || "");
  };

  const resetForm = () => {
    setEditingId(null);
    setFirstName("");
    setDob("");
    setSex("unspecified");
    setGaWeeks("");
    setGaDays("0");
    setBirthWeight("");
    setBirthNotes("");
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    const payload = {
      first_name: firstName,
      date_of_birth: dob,
      sex,
      gestational_age_weeks: gaWeeks ? Number(gaWeeks) : null,
      gestational_age_days: gaDays ? Number(gaDays) : 0,
      birth_weight_grams: birthWeight ? Number(birthWeight) : null,
      birth_history_notes: birthNotes || null,
    };
    try {
      if (editingId) {
        await api.put(`/infants/${editingId}`, payload);
        setSuccess("Infant profile updated.");
      } else {
        await api.post("/infants", payload);
        setSuccess("Infant profile created with privacy defaults (consents off by default).");
        resetForm();
      }
      await load();
    } catch (err: any) {
      setError(err?.message || "Could not save infant profile.");
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Infant Profiles</h1>
          <p className="text-sm text-[#5C616B]">
            Minimal personal identifiers only. Supports preterm corrected age automatically.
          </p>
        </div>
        {editingId && (
          <button onClick={resetForm} className="mw-btn-secondary">
            <Plus className="w-4 h-4" /> New Profile
          </button>
        )}
      </div>

      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={handleSubmit} className="mw-card p-6 space-y-4">
          <h2 className="font-semibold">
            {editingId ? `Edit Infant Profile #${editingId}` : "Create New Infant Profile"}
          </h2>
          <div>
            <label className="block text-xs font-semibold mb-1">First Name / Nickname</label>
            <input required value={firstName} onChange={(e) => setFirstName(e.target.value)} className="mw-input" />
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Date of Birth</label>
              <input type="date" required value={dob} onChange={(e) => setDob(e.target.value)} className="mw-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Sex (Optional)</label>
              <select value={sex} onChange={(e) => setSex(e.target.value)} className="mw-input">
                <option value="unspecified">Prefer not to specify</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
              </select>
            </div>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Gestational Age (weeks)</label>
              <input type="number" min={20} max={44} value={gaWeeks} onChange={(e) => setGaWeeks(e.target.value)} placeholder="e.g. 34" className="mw-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">GA Days (0-6)</label>
              <input type="number" min={0} max={6} value={gaDays} onChange={(e) => setGaDays(e.target.value)} className="mw-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Birth Weight (grams)</label>
              <input type="number" min={300} max={6500} value={birthWeight} onChange={(e) => setBirthWeight(e.target.value)} placeholder="e.g. 2150" className="mw-input" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Relevant Birth Information (Optional)</label>
            <textarea rows={3} value={birthNotes} onChange={(e) => setBirthNotes(e.target.value)} className="mw-input" />
          </div>
          <button type="submit" className="mw-btn-primary">
            <Save className="w-4 h-4" /> {editingId ? "Update Profile" : "Create Infant Profile"}
          </button>
        </form>

        <div className="space-y-3">
          <h2 className="font-semibold">Authorized Profiles ({infants.length})</h2>
          {infants.map((inf) => (
            <div key={inf.id} className="mw-card p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold">{inf.first_name}</span>
                <div className="flex gap-1.5">
                  {inf.is_synthetic && <Badge>Synthetic Demo</Badge>}
                  {inf.correction_applied && <Badge tone="coral">Corrected Age: {inf.corrected_age_months}m</Badge>}
                </div>
              </div>
              <p className="text-xs text-[#5C616B]">
                DOB: {inf.date_of_birth} • Chronological: {inf.chronological_age_months}m
                {inf.birth_weight_grams ? ` • Birth weight: ${inf.birth_weight_grams}g` : ""}
              </p>
              <div className="flex flex-wrap gap-2 pt-1">
                <button onClick={() => populateForm(inf)} className="mw-btn-secondary py-1 px-2.5 text-xs">
                  Edit
                </button>
                <Link to={`/infant/${inf.id}/development`} className="mw-btn-secondary py-1 px-2.5 text-xs">
                  Milestones
                </Link>
                <Link to={`/infant/${inf.id}/camera`} className="mw-btn-primary py-1 px-2.5 text-xs">
                  Camera
                </Link>
                <Link to={`/infant/${inf.id}/consent`} className="mw-btn-dark py-1 px-2.5 text-xs">
                  Consents
                </Link>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
