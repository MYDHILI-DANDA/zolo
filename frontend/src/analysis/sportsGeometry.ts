import { PoseLandmarkPoint } from "../pose/usePoseLandmarker";

function angle3(a: PoseLandmarkPoint, b: PoseLandmarkPoint, c: PoseLandmarkPoint): number | null {
  const bax = a.x - b.x;
  const bay = a.y - b.y;
  const bcx = c.x - b.x;
  const bcy = c.y - b.y;
  const mag1 = Math.hypot(bax, bay);
  const mag2 = Math.hypot(bcx, bcy);
  if (mag1 < 1e-5 || mag2 < 1e-5) return null;
  const cos = Math.max(-1, Math.min(1, (bax * bcx + bay * bcy) / (mag1 * mag2)));
  return Math.round((Math.acos(cos) * 180) / Math.PI);
}

export function computeLiveExerciseHint(
  exerciseSlug: string,
  landmarks: PoseLandmarkPoint[] | null
): string {
  if (!landmarks || landmarks.length < 29) {
    return "Waiting for pose landmarks inside frame...";
  }
  if (exerciseSlug === "pushup") {
    const elbow = angle3(landmarks[11], landmarks[13], landmarks[15]);
    const body = angle3(landmarks[11], landmarks[23], landmarks[27]);
    return `Live elbow angle: ${elbow ?? "--"}° | Body line: ${body ?? "--"}°`;
  }
  const lKnee = angle3(landmarks[23], landmarks[25], landmarks[27]);
  const rKnee = angle3(landmarks[24], landmarks[26], landmarks[28]);
  return `Live knee angles — Left: ${lKnee ?? "--"}° | Right: ${rKnee ?? "--"}°`;
}
