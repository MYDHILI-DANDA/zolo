import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Camera, CheckCircle2 } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const ExerciseDetailPage: React.FC = () => {
  const { slug = "squat" } = useParams();
  const [ex, setEx] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .get<any>(`/sports/exercises/${slug}`)
      .then(setEx)
      .catch((e) => setError(e?.message || "Exercise not found"))
      .finally(() => setLoading(false));
  }, [slug]);

  if (loading) return <LoadingSkeleton rows={4} />;
  if (error || !ex) return <ErrorBanner message={error || "Exercise not found"} />;

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Badge tone="coral">{ex.category}</Badge>
          <h1 className="mt-2 text-2xl font-bold">{ex.name}</h1>
          <p className="mt-1 text-sm text-[#5C616B]">{ex.description}</p>
        </div>
        <Link to={`/sports/assess/${ex.slug}/setup`} className="mw-btn-primary">
          <Camera className="w-4 h-4" /> Camera Setup & Record
        </Link>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="mw-card p-6">
          <h2 className="font-semibold mb-3">Step-by-Step Instructions</h2>
          <ol className="list-decimal list-inside space-y-2 text-sm text-[#343942]">
            {ex.step_by_step_instructions.map((step: string, idx: number) => (
              <li key={idx}>{step}</li>
            ))}
          </ol>
        </div>

        <div className="mw-card p-6 space-y-4">
          <div>
            <h2 className="font-semibold">Camera Positioning Guidance</h2>
            <p className="mt-1 text-sm text-[#4B505A]">{ex.camera_positioning_guidance}</p>
            <div className="mt-2 text-xs text-[#6A6F78]">
              Supported Views: <strong>{ex.supported_camera_views.join(", ")}</strong> (Recommended:{" "}
              <strong>{ex.recommended_view}</strong>)
            </div>
          </div>
          <div>
            <h3 className="font-semibold text-sm">Relevant Body Landmarks</h3>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {ex.relevant_landmarks.map((lm: string) => (
                <Badge key={lm}>{lm}</Badge>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="mw-card p-6">
          <h2 className="font-semibold mb-3">What MOVEWISE Analyses</h2>
          <ul className="space-y-2 text-sm text-[#343942]">
            {ex.analysis_configuration.measurable_dimensions.map((d: string) => (
              <li key={d} className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C] shrink-0 mt-0.5" />
                <span>{d}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="mw-card p-6">
          <h2 className="font-semibold mb-3">General Correction Guidance</h2>
          <ul className="space-y-2 text-sm text-[#343942]">
            {ex.general_correction_guidance.map((c: string) => (
              <li key={c} className="flex items-start gap-2">
                <span className="text-[#EA580C] font-bold">•</span>
                <span>{c}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};
