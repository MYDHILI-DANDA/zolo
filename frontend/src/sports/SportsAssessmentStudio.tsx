import React, { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import {
  Camera,
  Eye,
  EyeOff,
  Pause,
  Play,
  RefreshCw,
  Square,
  SwitchCamera,
  Upload,
} from "lucide-react";
import { api } from "../api/client";
import { useCamera } from "../camera/useCamera";
import { CapturedPoseFrame, usePoseLandmarker } from "../pose/usePoseLandmarker";
import { computeLiveExerciseHint } from "../analysis/sportsGeometry";
import { useAuth } from "../context/AuthContext";
import { Badge } from "../components/Badge";
import { ErrorBanner } from "../components/StatusStates";

export const SportsAssessmentStudio: React.FC = () => {
  const { slug = "squat" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [exercise, setExercise] = useState<any | null>(null);
  const [cameraView, setCameraView] = useState<"front" | "side">("front");
  const [step, setStep] = useState<"setup" | "live" | "review">(
    location.pathname.endsWith("/setup")
      ? "setup"
      : location.pathname.endsWith("/review")
      ? "review"
      : "live"
  );
  const [showSkeleton, setShowSkeleton] = useState(true);
  const [retainVideo, setRetainVideo] = useState(false);
  const [liveHint, setLiveHint] = useState("Position yourself in frame");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const overlayCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const capturedFramesRef = useRef<CapturedPoseFrame[]>([]);
  const rafRef = useRef<number | null>(null);
  const recStartRef = useRef<number>(0);

  const cam = useCamera();
  const pose = usePoseLandmarker();

  useEffect(() => {
    api
      .get<any>(`/sports/exercises/${slug}`)
      .then((ex) => {
        setExercise(ex);
        setCameraView(ex.recommended_view || "front");
      })
      .catch(() => {});
  }, [slug]);

  useEffect(() => {
    if (cam.status === "recorded") {
      setStep("review");
    }
  }, [cam.status]);

  // Pose detection loop while camera stream is ready/recording
  useEffect(() => {
    if (cam.status !== "ready" && cam.status !== "recording" && cam.status !== "paused") {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      return;
    }

    let lastSampleMs = 0;
    const loop = (now: number) => {
      const video = cam.videoRef.current;
      if (video && pose.modelReady && video.readyState >= 2) {
        if (now - lastSampleMs >= 100) {
          lastSampleMs = now;
          pose.estimateLighting(video);
          const lms = pose.detectAndDraw(video, overlayCanvasRef.current, showSkeleton);
          setLiveHint(computeLiveExerciseHint(slug, lms));

          if (cam.status === "recording" && lms) {
            capturedFramesRef.current.push({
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
  }, [cam.status, cam.videoRef, pose, showSkeleton, slug]);

  // Stop camera when leaving this page
  useEffect(() => {
    return () => {
      cam.stopStream();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleEnableCamera = async () => {
    setStep("live");
    await pose.initModel();
    await cam.startCamera();
  };

  const handleStartRecording = () => {
    capturedFramesRef.current = [];
    recStartRef.current = performance.now();
    cam.startRecording();
  };

  const handleRetake = async () => {
    capturedFramesRef.current = [];
    setSubmitError(null);
    setStep("live");
    await cam.retake();
  };

  const handleSubmitAssessment = async () => {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const session = await api.post<any>("/sports/analysis/submit", {
        exercise_slug: slug,
        camera_view: cameraView,
        duration_seconds: cam.elapsedSeconds || 1,
        lighting_score: pose.lightingScore,
        frames: capturedFramesRef.current,
      });

      if (retainVideo && cam.recordedBlob && user?.allow_video_retention) {
        const fd = new FormData();
        fd.append("file", cam.recordedBlob, `${slug}-${session.id}.webm`);
        await api.post(`/sports/sessions/${session.id}/video?explicit_retain=true`, fd);
      }

      cam.stopStream();
      navigate(`/sports/sessions/${session.id}`);
    } catch (err: any) {
      setSubmitError(err?.message || "Failed to submit movement assessment.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Badge tone="coral">Real Camera + MediaPipe Pose Landmarker</Badge>
          <h1 className="mt-1.5 text-2xl font-bold capitalize">{exercise?.name || slug} Studio</h1>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setStep("setup")}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
              step === "setup" ? "bg-[#181A1F] text-white" : "bg-white border border-[#E5E2DC]"
            }`}
          >
            1. Camera Positioning
          </button>
          <button
            onClick={() => setStep("live")}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
              step === "live" ? "bg-[#181A1F] text-white" : "bg-white border border-[#E5E2DC]"
            }`}
          >
            2. Live Camera & Skeleton
          </button>
          <button
            onClick={() => setStep("review")}
            disabled={!cam.recordedUrl}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold disabled:opacity-40 ${
              step === "review" ? "bg-[#181A1F] text-white" : "bg-white border border-[#E5E2DC]"
            }`}
          >
            3. Recording Review
          </button>
        </div>
      </div>

      {cam.error && <ErrorBanner message={cam.error} />}
      {pose.modelError && <ErrorBanner message={pose.modelError} />}
      {submitError && <ErrorBanner message={submitError} />}

      {step === "setup" && (
        <div className="mw-card p-6 space-y-4">
          <h2 className="font-semibold text-lg">Camera Positioning & View Selection</h2>
          <p className="text-sm text-[#4B505A]">
            {exercise?.camera_positioning_guidance ||
              "Place camera 2–3 meters away so your full body remains inside the frame."}
          </p>
          <div className="flex flex-wrap gap-3 items-center">
            <span className="text-xs font-semibold">Select Camera View:</span>
            {(["front", "side"] as const).map((v) => (
              <button
                key={v}
                onClick={() => setCameraView(v)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                  cameraView === v
                    ? "bg-[#EA580C] text-white"
                    : "border border-[#D4D0C8] bg-white"
                }`}
              >
                {v} view
              </button>
            ))}
          </div>
          <button onClick={handleEnableCamera} className="mw-btn-primary">
            <Camera className="w-4 h-4" /> Enable Camera & Pose Model
          </button>
        </div>
      )}

      {step !== "setup" && (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 mw-card p-4">
            {step === "live" ? (
              <div className="relative bg-[#111315] rounded-xl overflow-hidden aspect-video flex items-center justify-center">
                <video
                  ref={cam.videoRef}
                  playsInline
                  muted
                  className="w-full h-full object-contain"
                />
                <canvas
                  ref={overlayCanvasRef}
                  className="absolute inset-0 w-full h-full object-contain pointer-events-none"
                />
                {cam.status === "idle" && (
                  <button onClick={handleEnableCamera} className="absolute mw-btn-primary">
                    <Camera className="w-4 h-4" /> Request Camera Permission
                  </button>
                )}
                {cam.status === "recording" && (
                  <div className="absolute top-3 left-3 rounded-full bg-red-600 text-white px-3 py-1 text-xs font-bold flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-white animate-ping" />
                    REC {cam.elapsedSeconds}s
                  </div>
                )}
                {cam.status === "paused" && (
                  <div className="absolute top-3 left-3 rounded-full bg-amber-600 text-white px-3 py-1 text-xs font-bold">
                    PAUSED ({cam.elapsedSeconds}s)
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-[#111315] rounded-xl overflow-hidden aspect-video">
                {cam.recordedUrl && (
                  <video src={cam.recordedUrl} controls className="w-full h-full object-contain" />
                )}
              </div>
            )}

            {/* Controls bar */}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              {step === "live" ? (
                <div className="flex flex-wrap gap-2">
                  {cam.status === "ready" && (
                    <button onClick={handleStartRecording} className="mw-btn-primary">
                      <Play className="w-4 h-4" /> Start Recording
                    </button>
                  )}
                  {cam.status === "recording" && (
                    <>
                      <button onClick={cam.pauseRecording} className="mw-btn-secondary">
                        <Pause className="w-4 h-4" /> Pause
                      </button>
                      <button onClick={cam.stopRecording} className="mw-btn-dark">
                        <Square className="w-4 h-4" /> Stop
                      </button>
                    </>
                  )}
                  {cam.status === "paused" && (
                    <>
                      <button onClick={cam.resumeRecording} className="mw-btn-primary">
                        <Play className="w-4 h-4" /> Resume
                      </button>
                      <button onClick={cam.stopRecording} className="mw-btn-dark">
                        <Square className="w-4 h-4" /> Stop
                      </button>
                    </>
                  )}
                  <button
                    onClick={() => setShowSkeleton((s) => !s)}
                    className="mw-btn-secondary"
                  >
                    {showSkeleton ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
                    Skeleton Overlay: {showSkeleton ? "On" : "Off"}
                  </button>
                </div>
              ) : (
                <div className="flex flex-wrap gap-2">
                  <button onClick={handleRetake} className="mw-btn-secondary">
                    <RefreshCw className="w-4 h-4" /> Retake Recording
                  </button>
                  <button
                    onClick={handleSubmitAssessment}
                    disabled={submitting}
                    className="mw-btn-primary"
                  >
                    <Upload className="w-4 h-4" />
                    {submitting ? "Analyzing Landmarks..." : "Submit Assessment"}
                  </button>
                </div>
              )}

              {cam.devices.length > 1 && step === "live" && (
                <div className="flex items-center gap-2">
                  <SwitchCamera className="w-4 h-4 text-[#5C616B]" />
                  <select
                    value={cam.activeDeviceId}
                    onChange={(e) => cam.switchCamera(e.target.value)}
                    className="mw-input py-1 text-xs w-44"
                  >
                    {cam.devices.map((d) => (
                      <option key={d.deviceId} value={d.deviceId}>
                        {d.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>
          </div>

          {/* Live diagnostics side card */}
          <div className="mw-card p-5 space-y-4">
            <h2 className="font-semibold">Live Pose & Quality Diagnostics</h2>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-[#5C616B]">Pose Model</span>
                <Badge tone={pose.modelReady ? "success" : "warning"}>
                  {pose.modelLoading ? "Loading..." : pose.modelReady ? "Ready" : "Not loaded"}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C616B]">Body Visibility</span>
                <Badge tone={pose.bodyVisible ? "success" : "warning"}>
                  {pose.bodyVisible ? "Full body visible" : "Incomplete"}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C616B]">Landmark Confidence</span>
                <span className="font-semibold">{Math.round(pose.liveConfidence * 100)}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C616B]">Lighting Score</span>
                <Badge tone={pose.lightingScore >= 0.25 ? "success" : "danger"}>
                  {Math.round(pose.lightingScore * 100)}%
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C616B]">Frames Captured</span>
                <span className="font-semibold">{capturedFramesRef.current.length}</span>
              </div>
            </div>

            <div className="rounded-lg bg-[#F7F6F3] p-3 text-xs text-[#343942]">
              <div className="font-semibold mb-1">Live Joint Readout</div>
              {liveHint}
            </div>

            {user?.allow_video_retention && step === "review" && (
              <label className="flex items-start gap-2 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={retainVideo}
                  onChange={(e) => setRetainVideo(e.target.checked)}
                  className="mt-0.5 accent-[#EA580C]"
                />
                <span>Retain encrypted/private copy of this video in my account.</span>
              </label>
            )}

            <div className="text-[11px] text-[#6A6F78] border-t border-[#ECEAE4] pt-3">
              Frames are analyzed from real detected pose landmarks. Low lighting or missing body
              landmarks will be rejected instead of generating synthetic results.
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
