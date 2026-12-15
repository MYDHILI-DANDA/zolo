"""Developmental age correction and clinician-approved reference milestone criteria."""
from datetime import date
from typing import Any, Dict, List, Optional


def compute_age_metrics(
    dob: date,
    reference_date: Optional[date] = None,
    gestational_age_weeks: Optional[int] = None,
    gestational_age_days: Optional[int] = 0,
) -> Dict[str, Any]:
    """Compute chronological and preterm-corrected ages (AAP/CDC standard up to 24 months)."""
    ref = reference_date or date.today()
    days_old = max(0, (ref - dob).days)
    chron_months = round(days_old / 30.4375, 2)

    is_preterm = gestational_age_weeks is not None and gestational_age_weeks < 37
    corrected_months = chron_months
    if is_preterm and chron_months < 24.0:
        term_days = 40 * 7
        ga_total_days = (gestational_age_weeks * 7) + (gestational_age_days or 0)
        prematurity_days = max(0, term_days - ga_total_days)
        corrected_days = max(0, days_old - prematurity_days)
        corrected_months = round(corrected_days / 30.4375, 2)

    return {
        "chronological_age_months": chron_months,
        "corrected_age_months": corrected_months,
        "is_preterm": is_preterm,
        "correction_applied": is_preterm and chron_months < 24.0,
    }


REFERENCE_MILESTONES: List[Dict[str, Any]] = [
    {
        "code": "head_control_prone_2m",
        "expected_corrected_months": 2.0,
        "domain": "gross_motor",
        "title": "Holds head up briefly during supervised tummy time",
        "source": "CDC Learn the Signs. Act Early. (2022) — 2-month milestone checklist",
    },
    {
        "code": "symmetric_limb_kick_3m",
        "expected_corrected_months": 3.0,
        "domain": "gross_motor",
        "title": "Moves arms and legs actively on both sides when lying on back",
        "source": "WHO Motor Development Study & AAP Neuromotor Surveillance Guidance",
    },
    {
        "code": "head_steady_supported_4m",
        "expected_corrected_months": 4.0,
        "domain": "gross_motor",
        "title": "Holds head steady without support when held upright",
        "source": "CDC Learn the Signs. Act Early. (2022) — 4-month milestone checklist",
    },
    {
        "code": "rolls_tummy_to_back_6m",
        "expected_corrected_months": 6.0,
        "domain": "gross_motor",
        "title": "Rolls from tummy to back",
        "source": "CDC Learn the Signs. Act Early. (2022) — 6-month milestone checklist",
    },
    {
        "code": "sits_without_support_9m",
        "expected_corrected_months": 9.0,
        "domain": "gross_motor",
        "title": "Sits without support",
        "source": "WHO Motor Development Study (window 3.8–9.2 months) & CDC (2022)",
    },
    {
        "code": "pulls_to_stand_12m",
        "expected_corrected_months": 12.0,
        "domain": "gross_motor",
        "title": "Pulls up to stand and cruises along furniture",
        "source": "WHO Motor Development Study & CDC (2022) — 12-month milestone checklist",
    },
]
