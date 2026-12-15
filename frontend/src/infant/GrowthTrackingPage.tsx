import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Plus } from "lucide-react";
import { api } from "../api/client";
import { InfantGrowthChart } from "../charts/InfantGrowthChart";
import { ErrorBanner, LoadingSkeleton, SuccessBanner } from "../components/StatusStates";

export const GrowthTrackingPage: React.FC = () => {
  const { id } = useParams();
  const [records, setRecords] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [measuredDate, setMeasuredDate] = useState(new Date().toISOString().slice(0, 10));
  const [weightKg, setWeightKg] = useState("");
  const [lengthCm, setLengthCm] = useState("");
  const [headCm, setHeadCm] = useState("");
  const [notes, setNotes] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get<any[]>(`/infants/growth/${id}`);
      setRecords(res);
    } catch (e: any) {
      setError(e?.message || "Failed to load growth records");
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
      await api.post("/infants/growth", {
        infant_id: Number(id),
        measured_date: measuredDate,
        weight_kg: weightKg ? Number(weightKg) : null,
        length_cm: lengthCm ? Number(lengthCm) : null,
        head_circumference_cm: headCm ? Number(headCm) : null,
        notes: notes || null,
      });
      setWeightKg("");
      setLengthCm("");
      setHeadCm("");
      setNotes("");
      setSuccess("Growth measurement recorded.");
      await load();
    } catch (err: any) {
      setError(err?.message || "Could not add growth record.");
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Infant Growth Tracking</h1>
        <p className="text-sm text-[#5C616B]">Weight, length, and head circumference across corrected age.</p>
      </div>
      {error && <ErrorBanner message={error} />}
      {success && <SuccessBanner message={success} />}

      <div className="mw-card p-6">
        <h2 className="font-semibold mb-3">Longitudinal Growth Curve</h2>
        <InfantGrowthChart records={records} />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={submit} className="mw-card p-5 space-y-3">
          <h2 className="font-semibold flex items-center gap-2">
            <Plus className="w-4 h-4 text-[#EA580C]" /> Log Growth Measurement
          </h2>
          <input type="date" value={measuredDate} onChange={(e) => setMeasuredDate(e.target.value)} className="mw-input" />
          <div className="grid sm:grid-cols-3 gap-3">
            <input type="number" step="0.01" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} placeholder="Weight (kg)" className="mw-input" />
            <input type="number" step="0.1" value={lengthCm} onChange={(e) => setLengthCm(e.target.value)} placeholder="Length (cm)" className="mw-input" />
            <input type="number" step="0.1" value={headCm} onChange={(e) => setHeadCm(e.target.value)} placeholder="Head (cm)" className="mw-input" />
          </div>
          <input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Notes (optional)" className="mw-input" />
          <button type="submit" className="mw-btn-primary">Save Measurement</button>
        </form>

        <div className="mw-card p-5 overflow-x-auto">
          <h2 className="font-semibold mb-3">Measurement Log</h2>
          <table className="w-full text-xs text-left">
            <thead className="uppercase text-[#6A6F78] border-b border-[#E5E2DC]">
              <tr>
                <th className="py-2 pr-3">Date</th>
                <th className="py-2 pr-3">Weight</th>
                <th className="py-2 pr-3">Length</th>
                <th className="py-2">Head</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE4]">
              {records.map((r) => (
                <tr key={r.id}>
                  <td className="py-2 pr-3">{r.measured_date}</td>
                  <td className="py-2 pr-3">{r.weight_kg ?? "--"} kg</td>
                  <td className="py-2 pr-3">{r.length_cm ?? "--"} cm</td>
                  <td className="py-2">{r.head_circumference_cm ?? "--"} cm</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
