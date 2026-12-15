import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, Camera } from "lucide-react";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { ErrorBanner, LoadingSkeleton } from "../components/StatusStates";

export const ExerciseLibraryPage: React.FC = () => {
  const [exercises, setExercises] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<any[]>("/sports/exercises")
      .then(setExercises)
      .catch((e) => setError(e?.message || "Failed to load exercise library"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Exercise Library</h1>
        <p className="text-sm text-[#5C616B]">
          Review step-by-step instructions, supported camera views, and target pose landmarks before recording.
        </p>
      </div>
      {error && <ErrorBanner message={error} />}
      <div className="grid md:grid-cols-3 gap-6">
        {exercises.map((ex) => (
          <div key={ex.slug} className="mw-card p-6 flex flex-col justify-between">
            <div>
              <Badge tone="coral">{ex.category}</Badge>
              <h2 className="mt-3 text-xl font-bold">{ex.name}</h2>
              <p className="mt-2 text-sm text-[#4B505A]">{ex.description}</p>
              <div className="mt-4 text-xs text-[#5C616B]">
                <strong>Recommended view:</strong> {ex.recommended_view} ({ex.supported_camera_views.join(", ")})
              </div>
              <div className="mt-2 text-xs text-[#5C616B]">
                <strong>Landmarks tracked:</strong> {ex.relevant_landmarks.length}
              </div>
            </div>
            <div className="mt-6 flex flex-wrap gap-2">
              <Link to={`/sports/exercises/${ex.slug}`} className="mw-btn-secondary text-xs">
                <BookOpen className="w-3.5 h-3.5" /> Instructions
              </Link>
              <Link to={`/sports/assess/${ex.slug}/setup`} className="mw-btn-primary text-xs">
                <Camera className="w-3.5 h-3.5" /> Start Camera <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
