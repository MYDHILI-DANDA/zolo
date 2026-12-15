"""Exercise-specific sports biomechanics analysis using actual detected pose landmarks."""
import math
from typing import Any, Dict, List, Optional, Tuple
from app.sports.library import get_exercise

# MediaPipe Pose landmark indices
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28


def _angle_3pts(a: Dict[str, float], b: Dict[str, float], c: Dict[str, float]) -> Optional[float]:
    """Compute interior angle (degrees) at vertex b formed by points a-b-c."""
    ba_x, ba_y = a["x"] - b["x"], a["y"] - b["y"]
    bc_x, bc_y = c["x"] - b["x"], c["y"] - b["y"]
    mag_ba = math.hypot(ba_x, ba_y)
    mag_bc = math.hypot(bc_x, bc_y)
    if mag_ba < 1e-6 or mag_bc < 1e-6:
        return None
    cos_val = max(-1.0, min(1.0, (ba_x * bc_x + ba_y * bc_y) / (mag_ba * mag_bc)))
    return math.degrees(math.acos(cos_val))


def _vertical_inclination(top: Dict[str, float], bottom: Dict[str, float]) -> Optional[float]:
    """Angle (degrees) from vertical axis (0 = upright vertical)."""
    dx = top["x"] - bottom["x"]
    dy = bottom["y"] - top["y"]  # y grows downward in image coordinates
    mag = math.hypot(dx, dy)
    if mag < 1e-6:
        return None
    cos_val = max(-1.0, min(1.0, abs(dy) / mag))
    return math.degrees(math.acos(cos_val))


def _visible(lm: Dict[str, float], threshold: float = 0.5) -> bool:
    return (
        lm is not None
        and 0.0 <= lm.get("x", -1.0) <= 1.0
        and 0.0 <= lm.get("y", -1.0) <= 1.0
        and lm.get("visibility", 0.0) >= threshold
    )


def _mean(vals: List[float]) -> Optional[float]:
    return sum(vals) / len(vals) if vals else None


def _stdev(vals: List[float]) -> Optional[float]:
    if len(vals) < 2:
        return 0.0 if len(vals) == 1 else None
    m = sum(vals) / len(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))


def _count_flexion_reps(angles: List[float], min_prominence: float = 25.0) -> Tuple[int, List[int], bool]:
    """Count flexion valleys (lower angle = deeper bend) from an angle series."""
    if len(angles) < 8:
        return 0, [], False
    # Simple 3-point moving average smoothing
    smoothed = []
    for i in range(len(angles)):
        window = angles[max(0, i - 1): min(len(angles), i + 2)]
        smoothed.append(sum(window) / len(window))

    max_ang = max(smoothed)
    min_ang = min(smoothed)
    if (max_ang - min_ang) < min_prominence:
        return 0, [], False

    rep_threshold = max_ang - min_prominence * 0.65
    valleys: List[int] = []
    in_rep = False
    local_min_idx = 0
    local_min_val = 999.0
    for idx, val in enumerate(smoothed):
        if val < rep_threshold:
            if not in_rep:
                in_rep = True
                local_min_idx = idx
                local_min_val = val
            elif val < local_min_val:
                local_min_val = val
                local_min_idx = idx
        elif in_rep and val >= max_ang - min_prominence * 0.25:
            in_rep = False
            valleys.append(local_min_idx)

    return len(valleys), valleys, len(valleys) > 0


def _evaluate_quality(
    frames: List[Dict[str, Any]],
    required_indices: List[int],
    lighting_score: Optional[float],
) -> Dict[str, Any]:
    total = len(frames)
    if total < 8:
        return {
            "accepted": False,
            "quality_score": round(total / 8.0 * 30.0, 1),
            "quality_label": "insufficient",
            "reason": (
                f"Only {total} pose frames were captured. At least 8 frames with full body "
                "landmarks are required for reliable movement analysis."
            ),
            "valid_pose_frames": 0,
            "avg_visibility": 0.0,
        }

    valid_frames = 0
    vis_samples: List[float] = []
    missing_counts = {idx: 0 for idx in required_indices}

    for frame in frames:
        lms = frame.get("landmarks", [])
        if len(lms) < 29:
            continue
        frame_vis = []
        all_ok = True
        for idx in required_indices:
            lm = lms[idx]
            v = float(lm.get("visibility", 0.0))
            frame_vis.append(v)
            if not _visible(lm, 0.5):
                all_ok = False
                missing_counts[idx] += 1
        if frame_vis:
            vis_samples.append(sum(frame_vis) / len(frame_vis))
        if all_ok:
            valid_frames += 1

    valid_ratio = valid_frames / total
    avg_vis = _mean(vis_samples) or 0.0

    if lighting_score is not None and lighting_score < 0.22:
        return {
            "accepted": False,
            "quality_score": round(lighting_score * 100, 1),
            "quality_label": "insufficient",
            "reason": (
                "Poor lighting detected (frame brightness too low). Please improve room lighting "
                "and avoid strong backlighting before retaking."
            ),
            "valid_pose_frames": valid_frames,
            "avg_visibility": round(avg_vis, 3),
        }

    if valid_ratio < 0.45 or avg_vis < 0.52:
        most_missing_idx = max(missing_counts, key=lambda k: missing_counts[k])
        return {
            "accepted": False,
            "quality_score": round((valid_ratio * 0.6 + avg_vis * 0.4) * 100, 1),
            "quality_label": "insufficient",
            "reason": (
                f"Incomplete body visibility or low pose confidence (valid frames: {valid_frames}/{total}, "
                f"mean landmark visibility: {avg_vis:.2f}, most occluded landmark index: {most_missing_idx}). "
                "Step back so your full body stays inside the camera frame."
            ),
            "valid_pose_frames": valid_frames,
            "avg_visibility": round(avg_vis, 3),
        }

    score = round(min(100.0, (valid_ratio * 0.6 + avg_vis * 0.4) * 100), 1)
    label = "good" if score >= 75 else "moderate"
    return {
        "accepted": True,
        "quality_score": score,
        "quality_label": label,
        "reason": None,
        "valid_pose_frames": valid_frames,
        "avg_visibility": round(avg_vis, 3),
        "valid_ratio": round(valid_ratio, 3),
    }


def analyze_squat(frames: List[Dict[str, Any]], camera_view: str, quality: Dict[str, Any]) -> Dict[str, Any]:
    left_knee_angles: List[float] = []
    right_knee_angles: List[float] = []
    mean_knee_angles: List[float] = []
    trunk_inclinations: List[float] = []
    hip_angles: List[float] = []
    valgus_ratios: List[float] = []
    frame_timestamps: List[float] = []

    for f in frames:
        lms = f.get("landmarks", [])
        if len(lms) < 29:
            continue
        ls, rs = lms[L_SHOULDER], lms[R_SHOULDER]
        lh, rh = lms[L_HIP], lms[R_HIP]
        lk, rk = lms[L_KNEE], lms[R_KNEE]
        la, ra = lms[L_ANKLE], lms[R_ANKLE]

        lk_ang = _angle_3pts(lh, lk, la) if (_visible(lh) and _visible(lk) and _visible(la)) else None
        rk_ang = _angle_3pts(rh, rk, ra) if (_visible(rh) and _visible(rk) and _visible(ra)) else None
        if lk_ang is not None:
            left_knee_angles.append(lk_ang)
        if rk_ang is not None:
            right_knee_angles.append(rk_ang)
        if lk_ang is not None and rk_ang is not None:
            mean_knee_angles.append((lk_ang + rk_ang) / 2.0)
            frame_timestamps.append(float(f.get("t", len(frame_timestamps) * 0.1)))

        if _visible(ls) and _visible(rs) and _visible(lh) and _visible(rh):
            mid_sh = {"x": (ls["x"] + rs["x"]) / 2, "y": (ls["y"] + rs["y"]) / 2}
            mid_hp = {"x": (lh["x"] + rh["x"]) / 2, "y": (lh["y"] + rh["y"]) / 2}
            inc = _vertical_inclination(mid_sh, mid_hp)
            if inc is not None:
                trunk_inclinations.append(inc)

        if _visible(ls) and _visible(lh) and _visible(lk):
            h_ang = _angle_3pts(ls, lh, lk)
            if h_ang is not None:
                hip_angles.append(h_ang)

        if camera_view == "front" and _visible(lk) and _visible(rk) and _visible(la) and _visible(ra):
            ankle_dist = abs(la["x"] - ra["x"])
            knee_dist = abs(lk["x"] - rk["x"])
            if ankle_dist > 0.03:
                valgus_ratios.append(knee_dist / ankle_dist)

    reps, valley_indices, rep_reliable = _count_flexion_reps(mean_knee_angles, min_prominence=22.0)
    min_knee_flex = min(mean_knee_angles) if mean_knee_angles else None
    max_trunk_inc = max(trunk_inclinations) if trunk_inclinations else None
    avg_valgus = _mean(valgus_ratios) if camera_view == "front" else None

    symmetry_diff = None
    if left_knee_angles and right_knee_angles:
        symmetry_diff = abs((_mean(left_knee_angles) or 0) - (_mean(right_knee_angles) or 0))

    rep_depths = [mean_knee_angles[i] for i in valley_indices if i < len(mean_knee_angles)]
    consistency_sd = _stdev(rep_depths) if len(rep_depths) >= 2 else None

    hip_knee_ratio = None
    if min_knee_flex is not None and hip_angles:
        min_hip = min(hip_angles)
        if min_knee_flex > 1:
            hip_knee_ratio = min_hip / min_knee_flex

    conf = round(quality["avg_visibility"], 2)
    metrics: List[Dict[str, Any]] = [
        {
            "metric_key": "min_knee_angle_deg",
            "label": "Peak Knee Flexion Angle",
            "value": round(min_knee_flex, 1) if min_knee_flex is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": min_knee_flex is not None,
            "interpretation": (
                "Smaller angle reflects deeper squat knee bend; ~90° indicates parallel depth."
                if min_knee_flex is not None else "Insufficient knee landmark visibility."
            ),
            "reference_note": "Derived from hip-knee-ankle 2D landmarks.",
        },
        {
            "metric_key": "knee_ankle_width_ratio",
            "label": "Knee-to-Ankle Width Ratio",
            "value": round(avg_valgus, 2) if avg_valgus is not None else None,
            "unit": "ratio",
            "confidence": conf if camera_view == "front" else 0.0,
            "is_measurable": avg_valgus is not None,
            "interpretation": (
                "Values near or above 0.90 suggest knees stayed aligned over feet."
                if avg_valgus is not None else "Only reliably measurable in front camera view."
            ),
            "reference_note": "Front-view medial/lateral knee alignment proxy.",
        },
        {
            "metric_key": "max_trunk_inclination_deg",
            "label": "Peak Trunk Inclination",
            "value": round(max_trunk_inc, 1) if max_trunk_inc is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": max_trunk_inc is not None,
            "interpretation": "Measured tilt of mid-shoulder to mid-hip segment relative to vertical.",
            "reference_note": "Note: 2D front-view projection underestimates sagittal forward lean compared with side view.",
        },
        {
            "metric_key": "left_right_symmetry_diff_deg",
            "label": "Left-Right Knee Angle Difference",
            "value": round(symmetry_diff, 1) if symmetry_diff is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": symmetry_diff is not None,
            "interpretation": "Lower difference indicates more symmetrical left-right knee flexion.",
            "reference_note": "Mean bilateral knee flexion delta across valid frames.",
        },
        {
            "metric_key": "hip_knee_coordination_ratio",
            "label": "Hip-to-Knee Flexion Ratio",
            "value": round(hip_knee_ratio, 2) if hip_knee_ratio is not None else None,
            "unit": "ratio",
            "confidence": conf,
            "is_measurable": hip_knee_ratio is not None,
            "interpretation": "Values around 0.85–1.15 indicate balanced hip and knee contribution.",
            "reference_note": "Minimum hip angle relative to minimum knee angle.",
        },
        {
            "metric_key": "rep_depth_consistency_sd_deg",
            "label": "Rep-to-Rep Depth Variation",
            "value": round(consistency_sd, 1) if consistency_sd is not None else None,
            "unit": "deg SD",
            "confidence": conf if consistency_sd is not None else 0.0,
            "is_measurable": consistency_sd is not None,
            "interpretation": "Lower standard deviation indicates steadier depth across repetitions.",
            "reference_note": "Requires at least 2 clearly detected repetitions.",
        },
    ]

    observations: List[Dict[str, Any]] = []
    cues: List[str] = []

    if avg_valgus is not None and avg_valgus < 0.82:
        observations.append({
            "category": "Knee Alignment",
            "severity": "attention",
            "finding": "Inward knee narrowing observed during squat tracking.",
            "measured_evidence": f"Measured knee-to-ankle width ratio averaged {avg_valgus:.2f} across front-view frames.",
            "explanation": "A ratio below 0.82 suggests the knees moved inward relative to ankle stance width.",
            "correction_cue": "Gently press your knees outward to stay aligned over your mid-foot during descent and ascent.",
            "confidence": conf,
            "recommend_physio_review": True,
        })
        cues.append("Press knees softly outward to track over mid-foot.")
    elif avg_valgus is not None:
        observations.append({
            "category": "Knee Alignment",
            "severity": "info",
            "finding": "Knees maintained stable frontal alignment over stance width.",
            "measured_evidence": f"Measured knee-to-ankle width ratio averaged {avg_valgus:.2f}.",
            "explanation": "Knee spacing stayed well aligned relative to ankle spacing.",
            "correction_cue": "Continue maintaining even foot pressure as you descend.",
            "confidence": conf,
            "recommend_physio_review": False,
        })

    if symmetry_diff is not None and symmetry_diff > 10.0:
        observations.append({
            "category": "Left-Right Symmetry",
            "severity": "watch",
            "finding": "Noticeable left-right knee flexion asymmetry.",
            "measured_evidence": f"Average bilateral knee flexion difference was {symmetry_diff:.1f}°.",
            "explanation": "One knee showed greater average flexion than the other; camera angle or weight shift may contribute.",
            "correction_cue": "Check camera centering first, then focus on loading both feet evenly.",
            "confidence": conf,
            "recommend_physio_review": symmetry_diff > 15.0,
        })
        cues.append("Focus on equal weight distribution through left and right feet.")

    if max_trunk_inc is not None and max_trunk_inc > 35.0:
        observations.append({
            "category": "Trunk Inclination",
            "severity": "watch",
            "finding": "Pronounced trunk lean detected.",
            "measured_evidence": f"Peak measured trunk inclination from vertical was {max_trunk_inc:.1f}°.",
            "explanation": "Significant torso lean can reflect ankle mobility limits or shifting center of mass.",
            "correction_cue": "Keep chest lifted slightly and brace gently as hips move back.",
            "confidence": conf,
            "recommend_physio_review": False,
        })
        cues.append("Maintain an upright chest angle and controlled tempo.")

    if not observations:
        observations.append({
            "category": "Movement Overview",
            "severity": "info",
            "finding": "Controlled squat movement captured with adequate landmark quality.",
            "measured_evidence": f"Analyzed {quality['valid_pose_frames']} valid frames with mean landmark visibility {conf:.2f}.",
            "explanation": "Measured alignment and symmetry stayed within general non-flagged ranges.",
            "correction_cue": "Continue practicing steady tempo and full-frame camera placement.",
            "confidence": conf,
            "recommend_physio_review": False,
        })

    if not cues:
        cues = get_exercise("squat")["general_correction_guidance"][:3]

    key_frames = [
        {"label": f"Rep {idx + 1} Peak Depth", "frame_index": v_idx, "knee_angle_deg": round(mean_knee_angles[v_idx], 1)}
        for idx, v_idx in enumerate(valley_indices[:5])
    ]

    summary = (
        f"Squat analysis completed across {len(frames)} frames ({quality['valid_pose_frames']} high-visibility frames). "
        f"{'Detected ' + str(reps) + ' repetition(s). ' if rep_reliable else 'Repetition peaks were below threshold for reliable auto-counting. '}"
        "Measurements reflect 2D pose landmark geometry and are not a medical diagnosis."
    )

    return {
        "rep_count": reps if rep_reliable else None,
        "rep_counting_reliable": rep_reliable,
        "summary_text": summary,
        "metrics": metrics,
        "observations": observations,
        "correction_cues": cues,
        "key_frames": key_frames,
    }


def analyze_lunge(frames: List[Dict[str, Any]], camera_view: str, quality: Dict[str, Any]) -> Dict[str, Any]:
    front_knee_angles: List[float] = []
    left_knee_angles: List[float] = []
    right_knee_angles: List[float] = []
    trunk_inclinations: List[float] = []
    pelvis_tilts: List[float] = []
    lateral_knee_shifts: List[float] = []

    for f in frames:
        lms = f.get("landmarks", [])
        if len(lms) < 29:
            continue
        ls, rs = lms[L_SHOULDER], lms[R_SHOULDER]
        lh, rh = lms[L_HIP], lms[R_HIP]
        lk, rk = lms[L_KNEE], lms[R_KNEE]
        la, ra = lms[L_ANKLE], lms[R_ANKLE]

        lk_ang = _angle_3pts(lh, lk, la) if (_visible(lh) and _visible(lk) and _visible(la)) else None
        rk_ang = _angle_3pts(rh, rk, ra) if (_visible(rh) and _visible(rk) and _visible(ra)) else None
        if lk_ang is not None:
            left_knee_angles.append(lk_ang)
        if rk_ang is not None:
            right_knee_angles.append(rk_ang)
        if lk_ang is not None and rk_ang is not None:
            front_knee_angles.append(min(lk_ang, rk_ang))

        if _visible(ls) and _visible(rs) and _visible(lh) and _visible(rh):
            mid_sh = {"x": (ls["x"] + rs["x"]) / 2, "y": (ls["y"] + rs["y"]) / 2}
            mid_hp = {"x": (lh["x"] + rh["x"]) / 2, "y": (lh["y"] + rh["y"]) / 2}
            inc = _vertical_inclination(mid_sh, mid_hp)
            if inc is not None:
                trunk_inclinations.append(inc)

        if _visible(lh) and _visible(rh):
            pelvis_tilts.append(abs(lh["y"] - rh["y"]) * 100.0)

        if camera_view == "front" and _visible(lk) and _visible(la):
            lateral_knee_shifts.append(abs(lk["x"] - la["x"]) * 100.0)

    reps, valley_indices, rep_reliable = _count_flexion_reps(front_knee_angles, min_prominence=20.0)
    min_front_knee = min(front_knee_angles) if front_knee_angles else None
    max_trunk = max(trunk_inclinations) if trunk_inclinations else None
    balance_sway = _stdev(pelvis_tilts)
    lr_diff = (
        abs(min(left_knee_angles) - min(right_knee_angles))
        if left_knee_angles and right_knee_angles else None
    )
    rep_depths = [front_knee_angles[i] for i in valley_indices if i < len(front_knee_angles)]
    consistency_sd = _stdev(rep_depths) if len(rep_depths) >= 2 else None
    avg_knee_shift = _mean(lateral_knee_shifts) if lateral_knee_shifts else None

    conf = round(quality["avg_visibility"], 2)
    metrics = [
        {
            "metric_key": "lunge_min_knee_angle_deg",
            "label": "Peak Lunge Knee Flexion",
            "value": round(min_front_knee, 1) if min_front_knee is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": min_front_knee is not None,
            "interpretation": "Lower angle indicates deeper lunge flexion (~90° represents full split depth).",
            "reference_note": "Derived from deepest visible knee flexion per frame.",
        },
        {
            "metric_key": "lunge_trunk_inclination_deg",
            "label": "Peak Trunk Lean",
            "value": round(max_trunk, 1) if max_trunk is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": max_trunk is not None,
            "interpretation": "Lower values indicate a more upright torso during the split stance.",
            "reference_note": "Mid-shoulder to mid-hip angle from vertical.",
        },
        {
            "metric_key": "lunge_balance_sway",
            "label": "Pelvic Balance Variation",
            "value": round(balance_sway, 2) if balance_sway is not None else None,
            "unit": "% frame",
            "confidence": conf,
            "is_measurable": balance_sway is not None,
            "interpretation": "Lower variation indicates steadier lateral pelvic stability during the lunge.",
            "reference_note": "Standard deviation of left-right hip vertical level difference.",
        },
        {
            "metric_key": "lunge_lr_depth_diff_deg",
            "label": "Left-Right Knee Flexion Difference",
            "value": round(lr_diff, 1) if lr_diff is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": lr_diff is not None,
            "interpretation": "Reflects difference between left and right minimum knee angles in this clip.",
            "reference_note": "Note: in single-leg split squats, front and back knees naturally differ.",
        },
        {
            "metric_key": "lunge_front_knee_shift",
            "label": "Front-Knee Horizontal Drift",
            "value": round(avg_knee_shift, 2) if avg_knee_shift is not None else None,
            "unit": "% frame",
            "confidence": conf if camera_view == "front" else 0.0,
            "is_measurable": avg_knee_shift is not None,
            "interpretation": "Lower horizontal offset between knee and ankle reflects cleaner frontal tracking.",
            "reference_note": "Measurable in front camera view only.",
        },
        {
            "metric_key": "lunge_consistency_sd_deg",
            "label": "Repetition Consistency",
            "value": round(consistency_sd, 1) if consistency_sd is not None else None,
            "unit": "deg SD",
            "confidence": conf if consistency_sd is not None else 0.0,
            "is_measurable": consistency_sd is not None,
            "interpretation": "Lower deviation reflects more repeatable lunge depth across repetitions.",
            "reference_note": "Requires 2+ detected lunge repetitions.",
        },
    ]

    observations: List[Dict[str, Any]] = []
    cues: List[str] = []

    if balance_sway is not None and balance_sway > 2.2:
        observations.append({
            "category": "Balance & Pelvic Stability",
            "severity": "watch",
            "finding": "Noticeable lateral hip sway observed during lunge descent.",
            "measured_evidence": f"Pelvic vertical level variation measured {balance_sway:.2f}% of frame height.",
            "explanation": "A narrow foot track or rapid step can reduce side-to-side stability.",
            "correction_cue": "Widen your stance to hip-width tracks (like train rails) for steadier balance.",
            "confidence": conf,
            "recommend_physio_review": balance_sway > 3.5,
        })
        cues.append("Keep feet hip-width apart laterally rather than aligned in a single line.")

    if max_trunk is not None and max_trunk > 28.0:
        observations.append({
            "category": "Trunk Position",
            "severity": "watch",
            "finding": "Elevated forward or lateral trunk lean during lunge.",
            "measured_evidence": f"Peak trunk inclination reached {max_trunk:.1f}° from vertical.",
            "explanation": "Leaning excessively can shift load away from balanced lower-limb control.",
            "correction_cue": "Lower straight down between your legs while keeping ribs stacked over hips.",
            "confidence": conf,
            "recommend_physio_review": False,
        })
        cues.append("Lower vertically with an upright ribcage rather than pitching forward.")

    if not observations:
        observations.append({
            "category": "Lunge Control",
            "severity": "info",
            "finding": "Steady trunk and pelvic balance observed across captured frames.",
            "measured_evidence": f"Valid frames: {quality['valid_pose_frames']}/{len(frames)}, visibility {conf:.2f}.",
            "explanation": "Measured trunk lean and pelvic sway remained within steady ranges.",
            "correction_cue": "Continue alternating sides to compare left and right leg control over time.",
            "confidence": conf,
            "recommend_physio_review": False,
        })

    if not cues:
        cues = get_exercise("lunge")["general_correction_guidance"][:3]

    key_frames = [
        {"label": f"Rep {idx + 1} Bottom Position", "frame_index": v_idx, "knee_angle_deg": round(front_knee_angles[v_idx], 1)}
        for idx, v_idx in enumerate(valley_indices[:5])
    ]

    summary = (
        f"Lunge analysis completed across {len(frames)} frames ({quality['valid_pose_frames']} high-visibility frames). "
        f"{'Detected ' + str(reps) + ' repetition(s). ' if rep_reliable else 'Repetition count marked unreliable due to limited range of motion. '}"
        "Observations describe 2D posture measurements only and do not constitute clinical diagnosis."
    )

    return {
        "rep_count": reps if rep_reliable else None,
        "rep_counting_reliable": rep_reliable,
        "summary_text": summary,
        "metrics": metrics,
        "observations": observations,
        "correction_cues": cues,
        "key_frames": key_frames,
    }


def analyze_pushup(frames: List[Dict[str, Any]], camera_view: str, quality: Dict[str, Any]) -> Dict[str, Any]:
    elbow_angles: List[float] = []
    body_line_angles: List[float] = []

    for f in frames:
        lms = f.get("landmarks", [])
        if len(lms) < 29:
            continue
        ls, rs = lms[L_SHOULDER], lms[R_SHOULDER]
        le, re = lms[L_ELBOW], lms[R_ELBOW]
        lw, rw = lms[L_WRIST], lms[R_WRIST]
        lh, rh = lms[L_HIP], lms[R_HIP]
        la, ra = lms[L_ANKLE], lms[R_ANKLE]

        # Pick more visible side for elbow and body line
        l_score = (ls.get("visibility", 0) + le.get("visibility", 0) + lw.get("visibility", 0))
        r_score = (rs.get("visibility", 0) + re.get("visibility", 0) + rw.get("visibility", 0))
        if l_score >= r_score and _visible(ls) and _visible(le) and _visible(lw):
            e_ang = _angle_3pts(ls, le, lw)
            if e_ang is not None:
                elbow_angles.append(e_ang)
        elif _visible(rs) and _visible(re) and _visible(rw):
            e_ang = _angle_3pts(rs, re, rw)
            if e_ang is not None:
                elbow_angles.append(e_ang)

        if l_score >= r_score and _visible(ls) and _visible(lh) and _visible(la):
            b_ang = _angle_3pts(ls, lh, la)
            if b_ang is not None:
                body_line_angles.append(b_ang)
        elif _visible(rs) and _visible(rh) and _visible(ra):
            b_ang = _angle_3pts(rs, rh, ra)
            if b_ang is not None:
                body_line_angles.append(b_ang)

    reps, valley_indices, rep_reliable = _count_flexion_reps(elbow_angles, min_prominence=25.0)
    min_elbow = min(elbow_angles) if elbow_angles else None
    mean_body_line = _mean(body_line_angles)
    trunk_stability_sd = _stdev(body_line_angles)
    rep_depths = [elbow_angles[i] for i in valley_indices if i < len(elbow_angles)]
    consistency_sd = _stdev(rep_depths) if len(rep_depths) >= 2 else None

    conf = round(quality["avg_visibility"], 2)
    side_conf = conf if camera_view == "side" else round(conf * 0.65, 2)

    metrics = [
        {
            "metric_key": "pushup_body_line_deg",
            "label": "Shoulder-Hip-Ankle Alignment",
            "value": round(mean_body_line, 1) if mean_body_line is not None else None,
            "unit": "deg",
            "confidence": side_conf,
            "is_measurable": mean_body_line is not None,
            "interpretation": "Values close to 170–180° reflect a straight plank line from shoulders to ankles.",
            "reference_note": "Side view provides the clearest shoulder-hip-ankle alignment measurement.",
        },
        {
            "metric_key": "pushup_min_elbow_angle_deg",
            "label": "Peak Elbow Flexion Angle",
            "value": round(min_elbow, 1) if min_elbow is not None else None,
            "unit": "deg",
            "confidence": conf,
            "is_measurable": min_elbow is not None,
            "interpretation": "Smaller angles (~80–95°) indicate deeper lowering phase.",
            "reference_note": "Derived from shoulder-elbow-wrist landmarks.",
        },
        {
            "metric_key": "pushup_trunk_stability_sd_deg",
            "label": "Trunk Stability Variation",
            "value": round(trunk_stability_sd, 1) if trunk_stability_sd is not None else None,
            "unit": "deg SD",
            "confidence": side_conf,
            "is_measurable": trunk_stability_sd is not None,
            "interpretation": "Lower deviation indicates consistent core bracing without hip sag or piking.",
            "reference_note": "Standard deviation of shoulder-hip-ankle angle over frames.",
        },
        {
            "metric_key": "pushup_consistency_sd_deg",
            "label": "Repetition Depth Consistency",
            "value": round(consistency_sd, 1) if consistency_sd is not None else None,
            "unit": "deg SD",
            "confidence": conf if consistency_sd is not None else 0.0,
            "is_measurable": consistency_sd is not None,
            "interpretation": "Lower variation indicates uniform elbow depth across push-up repetitions.",
            "reference_note": "Requires 2+ detected repetitions.",
        },
    ]

    observations: List[Dict[str, Any]] = []
    cues: List[str] = []

    if mean_body_line is not None and mean_body_line < 160.0:
        observations.append({
            "category": "Trunk & Plank Alignment",
            "severity": "attention",
            "finding": "Hip sag or piking deviation from straight body line.",
            "measured_evidence": f"Mean shoulder-hip-ankle angle was {mean_body_line:.1f}° (straight line = 180°).",
            "explanation": "A body-line angle below 160° suggests hips dropped or rose relative to shoulders and ankles.",
            "correction_cue": "Brace glutes and abdominals before lowering; try an incline push-up if form breaks.",
            "confidence": side_conf,
            "recommend_physio_review": mean_body_line < 148.0,
        })
        cues.append("Engage glutes and core to hold a straight line from shoulders to ankles.")

    if trunk_stability_sd is not None and trunk_stability_sd > 7.5:
        observations.append({
            "category": "Trunk Stability",
            "severity": "watch",
            "finding": "Variable hip position across the push-up cycle.",
            "measured_evidence": f"Body-line angle standard deviation was {trunk_stability_sd:.1f}°.",
            "explanation": "Trunk alignment fluctuated between the top and bottom phases of the push-up.",
            "correction_cue": "Slow the lowering phase and move torso and hips as one rigid unit.",
            "confidence": side_conf,
            "recommend_physio_review": False,
        })
        cues.append("Move chest and hips together at a controlled tempo.")

    if not observations:
        observations.append({
            "category": "Push-up Form",
            "severity": "info",
            "finding": "Consistent shoulder-hip-ankle alignment and elbow tracking.",
            "measured_evidence": f"Valid frames: {quality['valid_pose_frames']}/{len(frames)}, visibility {conf:.2f}.",
            "explanation": "Measured body-line and elbow control remained consistent across frames.",
            "correction_cue": "Continue recording from side view for optimal joint angle visibility.",
            "confidence": side_conf,
            "recommend_physio_review": False,
        })

    if not cues:
        cues = get_exercise("pushup")["general_correction_guidance"][:3]

    key_frames = [
        {"label": f"Rep {idx + 1} Lowest Chest Position", "frame_index": v_idx, "elbow_angle_deg": round(elbow_angles[v_idx], 1)}
        for idx, v_idx in enumerate(valley_indices[:5])
    ]

    summary = (
        f"Push-up analysis completed across {len(frames)} frames ({quality['valid_pose_frames']} high-visibility frames). "
        f"{'Detected ' + str(reps) + ' repetition(s). ' if rep_reliable else 'Repetition counting requires clearer elbow flexion peaks. '}"
        "Results are movement-quality feedback and not a clinical evaluation."
    )

    return {
        "rep_count": reps if rep_reliable else None,
        "rep_counting_reliable": rep_reliable,
        "summary_text": summary,
        "metrics": metrics,
        "observations": observations,
        "correction_cues": cues,
        "key_frames": key_frames,
    }


def analyze_sports_movement(
    exercise_slug: str,
    camera_view: str,
    frames: List[Dict[str, Any]],
    duration_seconds: float,
    lighting_score: Optional[float] = None,
) -> Dict[str, Any]:
    """Dispatch exercise-specific analysis with strict landmark quality gating."""
    slug = exercise_slug.lower().strip()
    ex = get_exercise(slug)
    if not ex:
        raise ValueError(f"Unsupported exercise: {exercise_slug}")

    if slug == "pushup":
        required_indices = [L_SHOULDER, R_SHOULDER, L_ELBOW, R_ELBOW, L_HIP, R_HIP, L_ANKLE, R_ANKLE]
        # For side-view pushup, require at least one full side cleanly
        quality = _evaluate_quality(frames, [L_SHOULDER, L_HIP, L_ANKLE], lighting_score)
        if not quality["accepted"]:
            quality_r = _evaluate_quality(frames, [R_SHOULDER, R_HIP, R_ANKLE], lighting_score)
            if quality_r["accepted"]:
                quality = quality_r
    else:
        required_indices = [L_SHOULDER, R_SHOULDER, L_HIP, R_HIP, L_KNEE, R_KNEE, L_ANKLE, R_ANKLE]
        quality = _evaluate_quality(frames, required_indices, lighting_score)

    if not quality["accepted"]:
        return {
            "status": "rejected_low_quality",
            "quality_score": quality["quality_score"],
            "quality_label": quality["quality_label"],
            "rejection_reason": quality["reason"],
            "rep_count": None,
            "rep_counting_reliable": False,
            "frames_analyzed": len(frames),
            "valid_pose_frames": quality["valid_pose_frames"],
            "summary_text": (
                "Recording rejected due to insufficient landmark or lighting quality. "
                "No movement measurements were generated."
            ),
            "metrics": [],
            "observations": [],
            "correction_cues": [
                ex["camera_positioning_guidance"],
                "Ensure bright, even lighting and avoid dark backlighting.",
            ],
            "key_frames": [],
            "quality_details": quality,
        }

    if slug == "squat":
        result = analyze_squat(frames, camera_view, quality)
    elif slug == "lunge":
        result = analyze_lunge(frames, camera_view, quality)
    else:
        result = analyze_pushup(frames, camera_view, quality)

    result.update({
        "status": "completed",
        "quality_score": quality["quality_score"],
        "quality_label": quality["quality_label"],
        "rejection_reason": None,
        "frames_analyzed": len(frames),
        "valid_pose_frames": quality["valid_pose_frames"],
        "quality_details": quality,
    })
    return result
