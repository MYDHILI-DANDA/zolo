"""Infant movement CV analyzer with explicit suitability gating for adult-trained pose models."""
import math
from typing import Any, Dict, List, Optional

# MediaPipe Pose indices for limbs
L_SHOULDER, R_SHOULDER = 11, 12
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_ANKLE, R_ANKLE = 27, 28
LIMB_INDICES = [L_SHOULDER, R_SHOULDER, L_WRIST, R_WRIST, L_HIP, R_HIP, L_ANKLE, R_ANKLE]

POSE_MODEL_LABEL = "MediaPipe PoseLandmarker (adult-trained; infant suitability-gated)"


def _vis(lm: Dict[str, float], thresh: float = 0.48) -> bool:
    return (
        lm is not None
        and 0.0 <= lm.get("x", -1.0) <= 1.0
        and 0.0 <= lm.get("y", -1.0) <= 1.0
        and float(lm.get("visibility", 0.0)) >= thresh
    )


def _displacement(p1: Dict[str, float], p2: Dict[str, float]) -> float:
    return math.hypot(p2["x"] - p1["x"], p2["y"] - p1["y"])


def _stdev(vals: List[float]) -> float:
    if len(vals) < 2:
        return 0.0
    m = sum(vals) / len(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))


def analyze_infant_movement(
    frames: List[Dict[str, Any]],
    duration_seconds: float,
    posture_context: str = "supine_awake",
    lighting_score: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Evaluate infant pose suitability honestly before computing limb activity metrics.
    Never fabricates measurements; returns 'inconclusive' when reliability is insufficient.
    """
    total_frames = len(frames)
    if total_frames < 10:
        return {
            "pose_model_used": POSE_MODEL_LABEL,
            "suitability_status": "insufficient_quality",
            "quality_score": round(total_frames / 10.0 * 25.0, 1),
            "reliable_frames": 0,
            "inconclusive_reason": (
                f"Only {total_frames} frames captured. At least 10 valid frames are needed. "
                "An inconclusive clip cannot confirm or rule out developmental findings."
            ),
            "visibility_report": {"total_frames": total_frames, "reliable_frames": 0, "avg_visibility": 0.0},
            "measurements_json": {},
            "summary_text": (
                "Video quality or duration was insufficient for limb tracking. "
                "Please retake in bright, even lighting with the infant fully visible."
            ),
            "observations": [
                {
                    "domain": "quality",
                    "observation_text": "Insufficient recording frames for reliable infant limb tracking.",
                    "supporting_metrics": {"frames_analyzed": total_frames},
                    "confidence_note": "Inconclusive — insufficient data.",
                    "limitation_note": (
                        "Adult-trained pose models often lose infant landmarks in short or dimly lit clips. "
                        "Inconclusive recordings do not prove normal development."
                    ),
                }
            ],
        }

    if lighting_score is not None and lighting_score < 0.25:
        return {
            "pose_model_used": POSE_MODEL_LABEL,
            "suitability_status": "insufficient_quality",
            "quality_score": round(lighting_score * 100.0, 1),
            "reliable_frames": 0,
            "inconclusive_reason": (
                "Lighting was too dim for reliable infant limb landmark detection. "
                "Inconclusive video never rules out developmental concerns."
            ),
            "visibility_report": {"total_frames": total_frames, "reliable_frames": 0, "lighting_score": lighting_score},
            "measurements_json": {},
            "summary_text": "Lighting quality was too low for reliable pose landmark detection.",
            "observations": [
                {
                    "domain": "quality",
                    "observation_text": "Low ambient brightness prevented reliable infant landmark estimation.",
                    "supporting_metrics": {"lighting_score": round(lighting_score, 2)},
                    "confidence_note": "Inconclusive — poor lighting.",
                    "limitation_note": "Retake in soft daylight or evenly lit room without shadows over limbs.",
                }
            ],
        }

    reliable_frames = 0
    vis_list: List[float] = []
    valid_series: List[List[Dict[str, float]]] = []

    for f in frames:
        lms = f.get("landmarks", [])
        if len(lms) < 29:
            continue
        frame_vis = [float(lms[i].get("visibility", 0.0)) for i in LIMB_INDICES]
        vis_list.append(sum(frame_vis) / len(frame_vis))
        visible_count = sum(1 for i in LIMB_INDICES if _vis(lms[i], 0.48))
        # Require at least 6 of 8 key limb/trunk markers visible
        if visible_count >= 6:
            reliable_frames += 1
            valid_series.append(lms)

    avg_vis = sum(vis_list) / len(vis_list) if vis_list else 0.0
    reliable_ratio = reliable_frames / total_frames
    quality_score = round(min(100.0, (reliable_ratio * 0.6 + avg_vis * 0.4) * 100.0), 1)

    if reliable_ratio < 0.45 or avg_vis < 0.50 or len(valid_series) < 6:
        return {
            "pose_model_used": POSE_MODEL_LABEL,
            "suitability_status": "inconclusive",
            "quality_score": quality_score,
            "reliable_frames": reliable_frames,
            "inconclusive_reason": (
                f"Adult-trained pose model achieved reliable limb tracking in only {reliable_frames}/{total_frames} frames "
                f"(mean visibility {avg_vis:.2f}). Infant body proportions, curled posture, clothing, or camera angle "
                "can degrade adult-trained pose landmarks. An inconclusive recording never proves normal development."
            ),
            "visibility_report": {
                "total_frames": total_frames,
                "reliable_frames": reliable_frames,
                "reliable_ratio": round(reliable_ratio, 3),
                "avg_visibility": round(avg_vis, 3),
                "posture_context": posture_context,
            },
            "measurements_json": {},
            "summary_text": (
                "Pose landmarks were not reliably detected across enough frames; result marked INCONCLUSIVE."
            ),
            "observations": [
                {
                    "domain": "quality",
                    "observation_text": "Pose landmark reliability below threshold for infant limb measurement.",
                    "supporting_metrics": {
                        "reliable_frames": reliable_frames,
                        "total_frames": total_frames,
                        "mean_visibility": round(avg_vis, 3),
                    },
                    "confidence_note": "Inconclusive — adult pose model suitability gate triggered.",
                    "limitation_note": (
                        "MediaPipe Pose is trained predominantly on older children/adults. "
                        "Use a plain light background, minimal loose blankets, and overhead framing, or rely on clinician review."
                    ),
                }
            ],
        }

    # Compute limb movement displacements between consecutive reliable frames
    lw_steps, rw_steps, la_steps, ra_steps = [], [], [], []
    for i in range(1, len(valid_series)):
        prev_lms, curr_lms = valid_series[i - 1], valid_series[i]
        # Normalize by shoulder-hip torso length when available to reduce distance sensitivity
        torso_len = 0.25
        if _vis(curr_lms[L_SHOULDER]) and _vis(curr_lms[L_HIP]):
            d = _displacement(curr_lms[L_SHOULDER], curr_lms[L_HIP])
            if d > 0.05:
                torso_len = d

        if _vis(prev_lms[L_WRIST]) and _vis(curr_lms[L_WRIST]):
            lw_steps.append(_displacement(prev_lms[L_WRIST], curr_lms[L_WRIST]) / torso_len)
        if _vis(prev_lms[R_WRIST]) and _vis(curr_lms[R_WRIST]):
            rw_steps.append(_displacement(prev_lms[R_WRIST], curr_lms[R_WRIST]) / torso_len)
        if _vis(prev_lms[L_ANKLE]) and _vis(curr_lms[L_ANKLE]):
            la_steps.append(_displacement(prev_lms[L_ANKLE], curr_lms[L_ANKLE]) / torso_len)
        if _vis(prev_lms[R_ANKLE]) and _vis(curr_lms[R_ANKLE]):
            ra_steps.append(_displacement(prev_lms[R_ANKLE], curr_lms[R_ANKLE]) / torso_len)

    l_activity = sum(lw_steps) + sum(la_steps)
    r_activity = sum(rw_steps) + sum(ra_steps)
    total_activity = l_activity + r_activity
    lr_asymmetry_pct = (
        round(abs(l_activity - r_activity) / total_activity * 100.0, 1)
        if total_activity > 0.05 else None
    )

    all_steps = lw_steps + rw_steps + la_steps + ra_steps
    variability_index = round(_stdev(all_steps), 4) if all_steps else None
    mean_step = (sum(all_steps) / len(all_steps)) if all_steps else 0.0
    # Repeated burst ratio: fraction of frames showing active movement above threshold
    active_bursts = sum(1 for s in all_steps if s > 0.03)
    burst_ratio = round(active_bursts / len(all_steps), 3) if all_steps else 0.0

    measurements = {
        "left_limb_activity_index": round(l_activity, 3),
        "right_limb_activity_index": round(r_activity, 3),
        "left_right_asymmetry_pct": lr_asymmetry_pct,
        "movement_variability_sd": variability_index,
        "mean_normalized_displacement": round(mean_step, 4),
        "active_movement_frame_ratio": burst_ratio,
        "posture_context": posture_context,
    }

    observations: List[Dict[str, Any]] = [
        {
            "domain": "limb_movement",
            "observation_text": (
                f"Observed visible limb movement across {reliable_frames} reliable frames "
                f"(active frame ratio {burst_ratio:.0%})."
            ),
            "supporting_metrics": {
                "left_activity": round(l_activity, 3),
                "right_activity": round(r_activity, 3),
                "active_ratio": burst_ratio,
            },
            "confidence_note": f"Experimental 2D landmark tracking (visibility {avg_vis:.2f}).",
            "limitation_note": "Single recording does not constitute a clinical General Movements Assessment.",
        }
    ]

    if lr_asymmetry_pct is not None:
        asym_note = (
            "Noticeable left-right limb activity difference in this recording; camera angle or momentary posture may contribute."
            if lr_asymmetry_pct >= 25.0
            else "Left and right limb activity appeared broadly balanced during this clip."
        )
        observations.append({
            "domain": "symmetry",
            "observation_text": asym_note,
            "supporting_metrics": {"left_right_asymmetry_pct": lr_asymmetry_pct},
            "confidence_note": f"Based on normalized wrist + ankle displacement (visibility {avg_vis:.2f}).",
            "limitation_note": "Asymmetry in a single short video requires longitudinal confirmation and clinical exam.",
        })

    if variability_index is not None:
        observations.append({
            "domain": "variability",
            "observation_text": (
                f"Normalized limb movement variability SD measured {variability_index:.4f}."
            ),
            "supporting_metrics": {"movement_variability_sd": variability_index},
            "confidence_note": "Experimental kinematic proxy; not a validated clinical biomarker.",
            "limitation_note": "Cannot replace clinician Prechtl GMA or neurological examination.",
        })

    summary = (
        f"Suitability gate passed ({reliable_frames}/{total_frames} frames, mean visibility {avg_vis:.2f}). "
        "Measurements reflect experimental 2D infant limb tracking and require longitudinal and clinical context."
    )

    return {
        "pose_model_used": POSE_MODEL_LABEL,
        "suitability_status": "reliable_partial",
        "quality_score": quality_score,
        "reliable_frames": reliable_frames,
        "inconclusive_reason": None,
        "visibility_report": {
            "total_frames": total_frames,
            "reliable_frames": reliable_frames,
            "reliable_ratio": round(reliable_ratio, 3),
            "avg_visibility": round(avg_vis, 3),
            "posture_context": posture_context,
        },
        "measurements_json": measurements,
        "summary_text": summary,
        "observations": observations,
    }
