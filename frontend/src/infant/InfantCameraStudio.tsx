import React, { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Camera, Play, RefreshCw, ShieldAlert, Square, Upload } from "lucide-react";
import { api } from "../api/client";
import { useCamera } from "../camera/useCamera";
import { CapturedPoseFrame, usePoseLandmarker } from "../pose/usePoseLandmarker";
import { assessInfantLiveVisibility } from "../analysis/infantMotion";
import { Badge } from "../components/Badge";
import { ErrorBanner } from "../components/StatusStates";

export const InfantCameraStudio: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  const [consents, setConsents] = useState<any[]>([]);
  const [posture, setPosture] = useState<"supine_awake" | "prone_tummy_time" | "supported_sitting">("supine_awake");
  const [consentChecked, setConsentChecked] = useState(false);
  const [retainVideo, setRetainVideo] = useState(false);
  const [visStatus, setVisStatus] = useState("Enable camera to check infant visibility");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const overlayRef = useRef<HTMLCanvasElement | null>(null);
  const framesRef = useRef<CapturedPoseFrame[]>([]);
  const rafRef = useRef<number | null>(null);
  const recStartRef = useRef<number>(0);

  const cam = useCamera();
  const pose = usePoseLandmarker();

  useEffect(() => {
    api
      .get<any[]>(`/infants/${id}/consents`)
      .then(setConsents)
      .catch((e) => setError(e?.message || "Failed to load consent status"));
    return () => cam.stopStream();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const cameraConsentGranted = consents.some(
    (c) => c.consent_type === "camera_recording" && c.granted
  );
  const retentionConsentGranted = consents.some(
    (c) => c.consent_type === "video_retention" && c.granted
  );

  useEffect(() => {
    if (cam.status !== "ready" && cam.status !== "recording") {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      return;
    }
    let lastMs = 0;
    const loop = (now: number) => {
      const video = cam.videoRef.current;
      if (video && pose.modelReady && video.readyState >= 2) {
        if (now - lastMs >= 120) {
          lastMs = now;
          pose.estimateLighting(video);
          const lms = pose.detectAndDraw(video, overlayRef.current, true);
          setVisStatus(assessInfantLiveVisibility(lms).statusText);
          if (cam.status === "recording" && lms) {
            framesRef.current.push({
              t: Number(((performance.now() - recStartRef.current) / 1000).toFixed(2)),
              landmarks: lms,
            });
          }
        }
      }
      rafRef.current = requestAnimationFrame(loop);
    };
    rafRef.current = requestAnimationFrame(loop);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, [cam.status, cam.videoRef, pose]);

  const grantCameraConsentNow = async () => {
    const updated = await api.put<any>(`/infants/${id}/consents`, {
      consent_type: "camera_recording",
      granted: true,
    });
    setConsents((prev) => prev.map((c) => (c.consent_type === "camera_recording" ? updated : c)));
  };

  const enableCamera = async () => {
    if (!cameraConsentGranted || !consentChecked) {
      setError("Explicit parental consent is required before accessing the infant camera.");
      return;
    }
    setError(null);
    await pose.initModel();
    await cam.startCamera();
  };

  const submit = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const session = await api.post<any>("/infants/movement/submit", {
        infant_id: Number(id),
        consent_confirmed: consentChecked,
        posture_context: posture,
        duration_seconds: cam.elapsedSeconds || 1,
        lighting_score: pose.lightingScore,
        frames: framesRef.current,
      });

      if (retainVideo && retentionConsentGranted && cam.recordedBlob) {
        const fd = new FormData();
        fd.append("file", cam.recordedBlob, `infant-${id}-${session.id}.webm`);
        await api.post(`/infants/movement/sessions/${session.id}/video`, fd);
      }

      cam.stopStream();
      navigate(`/infant/${id}/observations`);
    } catch (err: any) {
      setError(err?.message || "Failed to submit movement recording");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Badge tone="dark">Privacy-First • Local Landmark Processing</Badge>
          <h1 className="mt-1.5 text-2xl font-bold">Infant Movement Camera Studio</h1>
        </div>
        <Link to={`/infant/${id}/consent`} className="mw-btn-secondary text-xs">
          Manage Consents
        </Link>
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 flex items-start gap-2.5">
        <ShieldAlert className="w-5 h-5 shrink-0 mt-0.5 text-amber-700" />
        <div>
          <strong>Clinical Safety & Model Suitability Notice:</strong> MediaPipe Pose is trained
          predominantly on older children and adults. If infant landmarks cannot be tracked reliably,
          MOVEWISE returns an <strong>inconclusive</strong> result. Never treat a single video—or an
          inconclusive result—as proving normal development or ruling out cerebral palsy. Raw video is{" "}
          <strong>not saved</strong> unless you explicitly enable video retention consent.
        </div>
      </div>

      {error && <ErrorBanner message={error} />}
      {cam.error && <ErrorBanner message={cam.error} />}
      {pose.modelError && <ErrorBanner message={pose.modelError} />}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 mw-card p-4">
          <div className="relative bg-[#111315] rounded-xl overflow-hidden aspect-video flex items-center justify-center">
            {cam.status === "recorded" && cam.recordedUrl ? (
              <video src={cam.recordedUrl} controls className="w-full h-full object-contain" />
            ) : (
              <>
                <video ref={cam.videoRef} playsInline muted className="w-full h-full object-contain" />
                <canvas ref={overlayRef} className="absolute inset-0 w-full h-full object-contain pointer-events-none" />
              </>
            )}
            {cam.status === "recording" && (
              <div className="absolute top-3 left-3 rounded-full bg-red-600 text-white px-3 py-1 text-xs font-bold">
                REC {cam.elapsedSeconds}s
              </div>
            )}
          </div>

          <div className="mt-4 flex flex-wrap gap-2">
            {cam.status === "idle" && (
              <button onClick={enableCamera} className="mw-btn-primary">
                <Camera className="w-4 h-4" /> Enable Camera
              </button>
            )}
            {cam.status === "ready" && (
              <button
                onClick={() => {
                  framesRef.current = [];
                  recStartRef.current = performance.now();
                  cam.startRecording();
                }}
                className="mw-btn-primary"
              >
                <Play className="w-4 h-4" /> Start Recording
              </button>
            )}
            {cam.status === "recording" && (
              <button onClick={cam.stopRecording} className="mw-btn-dark">
                <Square className="w-4 h-4" /> Stop Recording
              </button>
            )}
            {cam.status === "recorded" && (
              <>
                <button
                  onClick={() => {
                    framesRef.current = [];
                    cam.retake();
                  }}
                  className="mw-btn-secondary"
                >
                  <RefreshCw className="w-4 h-4" /> Retake
                </button>
                <button onClick={submit} disabled={submitting} className="mw-btn-primary">
                  <Upload className="w-4 h-4" /> {submitting ? "Processing..." : "Submit Observation"}
                </button>
              </>
            )}
          </div>
        </div>

        <div className="mw-card p-5 space-y-4">
          <h2 className="font-semibold">Parental Consent & Guidance</h2>
          {!cameraConsentGranted && (
            <div className="rounded-lg bg-red-50 border border-red-200 p-3 text-xs text-red-800 space-y-2">
              <div>Camera recording consent is currently disabled for this infant.</div>
              <button onClick={grantCameraConsentNow} className="mw-btn-primary py-1 text-xs">
                Grant Camera Recording Consent
              </button>
            </div>
          )}

          <label className="flex items-start gap-2 text-xs cursor-pointer">
            <input
              type="checkbox"
              checked={consentChecked}
              onChange={(e) => setConsentChecked(e.target.checked)}
              className="mt-0.5 accent-[#EA580C]"
            />
            <span>I am the authorized parent/guardian and consent to this visible recording session.</span>
          </label>

          <div>
            <label className="block text-xs font-semibold mb-1">Posture Context</label>
            <select value={posture} onChange={(e) => setPosture(e.target.value as any)} className="mw-input">
              <option value="supine_awake">Supine (Awake on Back)</option>
              <option value="prone_tummy_time">Prone (Tummy Time)</option>
              <option value="supported_sitting">Supported Sitting</option>
            </select>
          </div>

          <div className="rounded-lg bg-[#F7F6F3] p-3 text-xs space-y-1">
            <div><strong>Camera & Lighting Guidance:</strong></div>
            <p className="text-[#5C616B]">
              Place infant on a plain light mat in even daylight without loose blankets obscuring arms or legs.
            </p>
            <div className="pt-1 font-medium">Visibility: {visStatus}</div>
            <div>Lighting score: {Math.round(pose.lightingScore * 100)}%</div>
          </div>

          {retentionConsentGranted && cam.status === "recorded" && (
            <label className="flex items-start gap-2 text-xs cursor-pointer">
              <input
                type="checkbox"
                checked={retainVideo}
                onChange={(e) => setRetainVideo(e.target.checked)}
                className="mt-0.5 accent-[#EA580C]"
              />
              <span>Store private encrypted/authenticated copy (optional; video retention consent enabled).</span>
            </label>
          )}
        </div>
      </div>
    </div>
  );
};
