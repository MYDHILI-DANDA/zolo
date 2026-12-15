import { useCallback, useEffect, useRef, useState } from "react";
import { FilesetResolver, PoseLandmarker, NormalizedLandmark } from "@mediapipe/tasks-vision";

export interface PoseLandmarkPoint {
  x: number;
  y: number;
  z: number;
  visibility: number;
}

export interface CapturedPoseFrame {
  t: number;
  landmarks: PoseLandmarkPoint[];
}

const POSE_CONNECTIONS: Array<[number, number]> = [
  [11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
  [11, 23], [12, 24], [23, 24],
  [23, 25], [25, 27], [24, 26], [26, 28],
  [27, 29], [29, 31], [28, 30], [30, 32],
];

const MODEL_URL =
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task";
const WASM_CDN =
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.18/wasm";

export function usePoseLandmarker() {
  const landmarkerRef = useRef<PoseLandmarker | null>(null);
  const lightingCanvasRef = useRef<HTMLCanvasElement | null>(null);

  const [modelReady, setModelReady] = useState(false);
  const [modelLoading, setModelLoading] = useState(false);
  const [modelError, setModelError] = useState<string | null>(null);
  const [liveConfidence, setLiveConfidence] = useState<number>(0);
  const [lightingScore, setLightingScore] = useState<number>(0.7);
  const [bodyVisible, setBodyVisible] = useState<boolean>(false);

  const initModel = useCallback(async () => {
    if (landmarkerRef.current) {
      setModelReady(true);
      return;
    }
    setModelLoading(true);
    setModelError(null);
    try {
      const vision = await FilesetResolver.forVisionTasks(WASM_CDN);
      const landmarker = await PoseLandmarker.createFromOptions(vision, {
        baseOptions: {
          modelAssetPath: MODEL_URL,
          delegate: "GPU",
        },
        runningMode: "VIDEO",
        numPoses: 1,
        minPoseDetectionConfidence: 0.5,
        minPosePresenceConfidence: 0.5,
        minTrackingConfidence: 0.5,
      });
      landmarkerRef.current = landmarker;
      setModelReady(true);
    } catch (err: any) {
      // Retry CPU delegate if GPU WebGL delegate fails
      try {
        const vision = await FilesetResolver.forVisionTasks(WASM_CDN);
        const landmarker = await PoseLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: MODEL_URL,
            delegate: "CPU",
          },
          runningMode: "VIDEO",
          numPoses: 1,
        });
        landmarkerRef.current = landmarker;
        setModelReady(true);
      } catch (err2: any) {
        setModelError(
          err2?.message ||
            "Unable to load MediaPipe PoseLandmarker model. Ensure internet access for WASM/model weights or check browser WebGL support."
        );
      }
    } finally {
      setModelLoading(false);
    }
  }, []);

  const estimateLighting = useCallback((video: HTMLVideoElement): number => {
    if (!lightingCanvasRef.current) {
      lightingCanvasRef.current = document.createElement("canvas");
      lightingCanvasRef.current.width = 64;
      lightingCanvasRef.current.height = 48;
    }
    const ctx = lightingCanvasRef.current.getContext("2d");
    if (!ctx || video.videoWidth === 0) return 0.7;
    ctx.drawImage(video, 0, 0, 64, 48);
    const data = ctx.getImageData(0, 0, 64, 48).data;
    let totalLum = 0;
    const pixels = data.length / 4;
    for (let i = 0; i < data.length; i += 4) {
      totalLum += (0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]) / 255;
    }
    const avg = totalLum / pixels;
    setLightingScore(Number(avg.toFixed(2)));
    return avg;
  }, []);

  const detectAndDraw = useCallback(
    (
      video: HTMLVideoElement,
      overlayCanvas: HTMLCanvasElement | null,
      showSkeleton: boolean
    ): PoseLandmarkPoint[] | null => {
      if (!landmarkerRef.current || video.readyState < 2 || video.videoWidth === 0) {
        return null;
      }

      const nowMs = performance.now();
      const result = landmarkerRef.current.detectForVideo(video, nowMs);
      const rawPose: NormalizedLandmark[] | undefined = result.landmarks?.[0];

      if (overlayCanvas) {
        if (overlayCanvas.width !== video.videoWidth || overlayCanvas.height !== video.videoHeight) {
          overlayCanvas.width = video.videoWidth;
          overlayCanvas.height = video.videoHeight;
        }
        const ctx = overlayCanvas.getContext("2d");
        if (ctx) {
          ctx.clearRect(0, 0, overlayCanvas.width, overlayCanvas.height);
          if (rawPose && showSkeleton) {
            ctx.lineWidth = 3;
            ctx.strokeStyle = "#EA580C";
            for (const [a, b] of POSE_CONNECTIONS) {
              const p1 = rawPose[a];
              const p2 = rawPose[b];
              if (p1 && p2 && (p1.visibility ?? 0) > 0.45 && (p2.visibility ?? 0) > 0.45) {
                ctx.beginPath();
                ctx.moveTo(p1.x * overlayCanvas.width, p1.y * overlayCanvas.height);
                ctx.lineTo(p2.x * overlayCanvas.width, p2.y * overlayCanvas.height);
                ctx.stroke();
              }
            }
            for (let idx = 11; idx < rawPose.length; idx++) {
              const p = rawPose[idx];
              if (p && (p.visibility ?? 0) > 0.45) {
                ctx.beginPath();
                ctx.arc(p.x * overlayCanvas.width, p.y * overlayCanvas.height, 5, 0, Math.PI * 2);
                ctx.fillStyle = "#FDFCFB";
                ctx.fill();
                ctx.strokeStyle = "#181A1F";
                ctx.lineWidth = 2;
                ctx.stroke();
              }
            }
          }
        }
      }

      if (!rawPose || rawPose.length < 29) {
        setLiveConfidence(0);
        setBodyVisible(false);
        return null;
      }

      const points: PoseLandmarkPoint[] = rawPose.map((lm) => ({
        x: Number(lm.x.toFixed(4)),
        y: Number(lm.y.toFixed(4)),
        z: Number((lm.z ?? 0).toFixed(4)),
        visibility: Number((lm.visibility ?? 0).toFixed(3)),
      }));

      const keyIndices = [11, 12, 23, 24, 25, 26, 27, 28];
      const visSum = keyIndices.reduce((acc, idx) => acc + (points[idx]?.visibility ?? 0), 0);
      const meanVis = visSum / keyIndices.length;
      setLiveConfidence(Number(meanVis.toFixed(2)));
      const visibleCount = keyIndices.filter((idx) => (points[idx]?.visibility ?? 0) >= 0.5).length;
      setBodyVisible(visibleCount >= 6);

      return points;
    },
    []
  );

  useEffect(() => {
    return () => {
      if (landmarkerRef.current) {
        landmarkerRef.current.close();
        landmarkerRef.current = null;
      }
    };
  }, []);

  return {
    modelReady,
    modelLoading,
    modelError,
    liveConfidence,
    lightingScore,
    bodyVisible,
    initModel,
    estimateLighting,
    detectAndDraw,
  };
}
