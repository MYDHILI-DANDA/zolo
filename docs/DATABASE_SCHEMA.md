# MOVEWISE Database Schema

Configured via SQLAlchemy (`backend/app/models/`) and Alembic (`backend/alembic/`).

## Shared Tables
- `roles`: RBAC roles (`sports_user`, `parent`, `sports_physio`, `infant_clinician`, `admin`).
- `users`: Email, bcrypt `password_hash`, `role_id`, `token_version`, `is_demo`, `onboarding_completed`.
- `user_profiles`: Full name, organization, credentials, privacy flags (`allow_local_analytics`, `allow_video_retention`).
- `notifications`: User-targeted notifications scoped by `module` (`shared` | `sports` | `infant`).
- `audit_logs`: Security audit trail recording actor, action, resource, module, and timestamp.
- `chat_messages`: AI Assistant history separated by `module_context` (`sports` | `infant`).

## Sports Tables
- `sports_sessions`: Exercise slug, camera view, quality score/label, rejection reason, reliable rep count, cues, optional private video key.
- `sports_metrics`: Individual measurable metrics with `value`, `unit`, `confidence`, `is_measurable`, and `interpretation`.
- `sports_observations`: Explainable movement findings separating `measured_evidence` from `explanation` and `correction_cue`.
- `sports_session_shares`: Explicit user-permission shares targeting a `sports_physio`.
- `sports_reviews`: Physiotherapist status, professional notes, and user feedback.
- `sports_goals`: User-saved exercise improvement goals.

## Infant Tables
- `infants`: Parent-owned minimal profile (first name, DOB, gestational age, birth weight, birth notes).
- `infant_development_records`: Milestones and observations with `source_type`, `corrected_age_months`, and `reference_source`.
- `infant_growth_records`: Weight, length, head circumference over corrected age.
- `infant_movement_sessions` & `infant_movement_observations`: Suitability-gated camera analysis sessions (`reliable_partial` | `inconclusive` | `insufficient_quality`).
- `infant_screening_flags`: Longitudinal CP-related early-risk flags with contributing records, dates, limitations, and review rationale.
- `infant_clinical_assessments`: Clinician-entered assessments (`clinician_entered`).
- `infant_referrals` & `infant_followups`: Specialist referrals and scheduled follow-up status.
- `infant_consents` & `infant_session_shares`: Per-infant parental consents (`camera_recording`, `video_retention`, `clinician_sharing`) and clinician authorization records.
