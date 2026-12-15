"""Longitudinal CP-related early-risk screening support engine (transparent rules, non-diagnostic)."""
from typing import Any, Dict, List
from app.infant.references import compute_age_metrics
from app.models.infant import (
    Infant,
    InfantClinicalAssessment,
    InfantDevelopmentRecord,
    InfantMovementSession,
)


def run_longitudinal_screening(
    infant: Infant,
    dev_records: List[InfantDevelopmentRecord],
    mov_sessions: List[InfantMovementSession],
    clinical_assessments: List[InfantClinicalAssessment],
) -> List[Dict[str, Any]]:
    """
    Generate explainable, non-diagnostic early-risk screening observation flags
    from longitudinal infant records. Never diagnoses CP or invents probabilities.
    """
    flags: List[Dict[str, Any]] = []
    ages = compute_age_metrics(
        dob=infant.date_of_birth,
        gestational_age_weeks=infant.gestational_age_weeks,
        gestational_age_days=infant.gestational_age_days,
    )

    # Rule 1: Preterm / Very Low Birth Weight baseline surveillance context
    ga = infant.gestational_age_weeks
    bw = infant.birth_weight_grams
    if (ga is not None and ga < 34) or (bw is not None and bw < 1800):
        reasons = []
        if ga is not None and ga < 34:
            reasons.append(f"gestational age {ga} weeks")
        if bw is not None and bw < 1800:
            reasons.append(f"birth weight {bw} g")
        flags.append({
            "flag_code": "BIRTH_CONTEXT_SURVEILLANCE",
            "severity": "watch",
            "title": "Preterm / Low Birth Weight Developmental Surveillance Context",
            "what_observed": (
                f"Recorded birth history includes {', '.join(reasons)} "
                f"(current corrected age: {ages['corrected_age_months']} months)."
            ),
            "contributing_records": [f"Infant profile #{infant.id} birth metadata"],
            "contributing_dates": [infant.date_of_birth.isoformat()],
            "supporting_evidence": (
                "Infants born <34 weeks gestation or <1800 g benefit from structured longitudinal motor "
                "follow-up using corrected age."
            ),
            "confidence_note": "High factual certainty (parent/clinician entered birth metadata).",
            "data_quality_limitations": "Birth risk context alone does not indicate motor impairment or cerebral palsy.",
            "why_review_appropriate": (
                "Routine paediatric developmental surveillance helps ensure early supportive guidance if delays emerge."
            ),
        })

    # Rule 2: Repeated movement asymmetry across >= 2 reliable movement sessions
    reliable_sessions = [
        s for s in sorted(mov_sessions, key=lambda x: x.created_at)
        if s.suitability_status == "reliable_partial" and isinstance(s.measurements_json, dict)
    ]
    asym_sessions = [
        s for s in reliable_sessions
        if (s.measurements_json.get("left_right_asymmetry_pct") or 0.0) >= 25.0
    ]
    if len(asym_sessions) >= 2:
        vals = [s.measurements_json["left_right_asymmetry_pct"] for s in asym_sessions]
        flags.append({
            "flag_code": "REPEATED_LIMB_ASYMMETRY",
            "severity": "clinician_review_suggested",
            "title": "Repeated Left-Right Limb Activity Asymmetry Across Sessions",
            "what_observed": (
                f"Persistent left-right limb activity asymmetry >=25% was measured across {len(asym_sessions)} "
                f"separate recording sessions ({', '.join(f'{v}%' for v in vals)})."
            ),
            "contributing_records": [f"Movement session #{s.id}" for s in asym_sessions],
            "contributing_dates": [s.created_at.date().isoformat() for s in asym_sessions],
            "supporting_evidence": (
                "Repeated asymmetric limb movement across independent dates is more informative than a single video."
            ),
            "confidence_note": (
                "Moderate experimental tracking confidence; derived from adult-trained 2D pose landmarks."
            ),
            "data_quality_limitations": (
                "Camera angle, lighting, or one-sided toy stimulation can bias 2D limb displacement. "
                "Experimental pose tracking is not a validated CP diagnostic tool."
            ),
            "why_review_appropriate": (
                "A paediatrician or paediatric physiotherapist can evaluate tone, posture, and symmetric motor repertoire in person."
            ),
        })

    # Rule 3: Low movement variability across >= 2 reliable sessions
    low_var_sessions = [
        s for s in reliable_sessions
        if s.measurements_json.get("movement_variability_sd") is not None
        and s.measurements_json["movement_variability_sd"] < 0.015
    ]
    if len(low_var_sessions) >= 2:
        flags.append({
            "flag_code": "REDUCED_MOVEMENT_VARIABILITY",
            "severity": "clinician_review_suggested",
            "title": "Reduced Limb Movement Variability Across Multiple Recordings",
            "what_observed": (
                f"Lower normalized movement variability SD (<0.015) appeared in {len(low_var_sessions)} sessions."
            ),
            "contributing_records": [f"Movement session #{s.id}" for s in low_var_sessions],
            "contributing_dates": [s.created_at.date().isoformat() for s in low_var_sessions],
            "supporting_evidence": (
                "Consistent low kinematic variability across multiple awake recordings warrants clinical observation."
            ),
            "confidence_note": "Low-to-moderate experimental confidence (2D proxy metric).",
            "data_quality_limitations": (
                "Infant drowsiness, swaddling, or brief clips can reduce measured variability. "
                "Cannot substitute for Prechtl General Movements Assessment."
            ),
            "why_review_appropriate": (
                "Clinician observation of awake spontaneous movement quality provides authoritative assessment."
            ),
        })

    # Rule 4: Multiple developmental concerns / delayed milestones
    concern_records = [
        r for r in dev_records
        if r.status in ("concern_noted", "not_yet_observed")
    ]
    if len(concern_records) >= 2:
        flags.append({
            "flag_code": "MILESTONE_CONCERNS_RECORDED",
            "severity": "clinician_review_suggested",
            "title": "Multiple Unobserved or Flagged Developmental Milestones",
            "what_observed": (
                f"{len(concern_records)} developmental records were marked 'concern_noted' or 'not_yet_observed'."
            ),
            "contributing_records": [f"Dev record #{r.id}: {r.title}" for r in concern_records[:6]],
            "contributing_dates": [r.recorded_date.isoformat() for r in concern_records[:6]],
            "supporting_evidence": (
                "Longitudinal milestone logs highlight domains where expected motor skills have not yet appeared."
            ),
            "confidence_note": "Parent/clinician reported observations relative to CDC/WHO milestone windows.",
            "data_quality_limitations": (
                "Parent-reported checklists can vary in timing interpretation; corrected age should be confirmed by a clinician."
            ),
            "why_review_appropriate": (
                "Discussing milestone progress with a paediatric clinician supports timely early-intervention guidance."
            ),
        })

    # Rule 5: Repeated inconclusive videos (safety guard against false reassurance)
    inconclusive_sessions = [
        s for s in mov_sessions
        if s.suitability_status in ("inconclusive", "insufficient_quality")
    ]
    if len(inconclusive_sessions) >= 2 and len(reliable_sessions) == 0:
        flags.append({
            "flag_code": "INCONCLUSIVE_CAMERA_DATA",
            "severity": "watch",
            "title": "Repeated Inconclusive Video Quality — Cannot Screen via Camera",
            "what_observed": (
                f"{len(inconclusive_sessions)} movement recordings could not achieve reliable landmark tracking."
            ),
            "contributing_records": [f"Movement session #{s.id}" for s in inconclusive_sessions],
            "contributing_dates": [s.created_at.date().isoformat() for s in inconclusive_sessions],
            "supporting_evidence": "Pose landmark visibility fell below minimum suitability thresholds.",
            "confidence_note": "Inconclusive data quality.",
            "data_quality_limitations": (
                "IMPORTANT: An inconclusive video NEVER proves normal motor development and must not delay "
                "in-person clinical assessment if you have any concerns."
            ),
            "why_review_appropriate": (
                "If camera recordings remain inconclusive, an in-person clinical developmental check is recommended."
            ),
        })

    # If no flags triggered and there is baseline data, emit an informational summary note (never claiming CP is ruled out)
    if not flags and (dev_records or reliable_sessions or clinical_assessments):
        flags.append({
            "flag_code": "ROUTINE_MONITORING_STATUS",
            "severity": "info",
            "title": "No Longitudinal Screening Flags Triggered in Current Records",
            "what_observed": (
                f"Evaluated {len(dev_records)} developmental records and {len(reliable_sessions)} reliable movement session(s)."
            ),
            "contributing_records": [f"Infant #{infant.id} longitudinal log"],
            "contributing_dates": [infant.date_of_birth.isoformat()],
            "supporting_evidence": "Current stored entries did not trigger automated asymmetry or milestone concern rules.",
            "confidence_note": "Informational summary of stored records only.",
            "data_quality_limitations": (
                "Automated screening CANNOT rule out cerebral palsy or developmental conditions. "
                "Continue routine paediatric well-child visits."
            ),
            "why_review_appropriate": (
                "Consult your paediatrician promptly anytime you notice stiffness, asymmetry, or milestone concerns."
            ),
        })

    return flags
