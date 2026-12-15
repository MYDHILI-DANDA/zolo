import { PoseLandmarkPoint } from "../pose/usePoseLandmarker";

export function assessInfantLiveVisibility(landmarks: PoseLandmarkPoint[] | null): {
  statusText: string;
  reliableCount: number;
} {
  if (!landmarks || landmarks.length < 29) {
    return { statusText: "No pose landmarks detected yet", reliableCount: 0 };
  }
  const indices = [11, 12, 15, 16, 23, 24, 27, 28];
  const reliableCount = indices.filter((i) => (landmarks[i]?.visibility ?? 0) >= 0.48).length;
  if (reliableCount >= 6) {
    return {
      statusText: `Limb markers visible (${reliableCount}/8) — keep infant unobstructed`,
      reliableCount,
    };
  }
  return {
    statusText: `Partial visibility (${reliableCount}/8) — adult-trained model may mark clip inconclusive`,
    reliableCount,
  };
}
