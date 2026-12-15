"""Database seeding for MOVEWISE roles and clearly labelled synthetic demo records."""
from datetime import date, datetime, timedelta, timezone
from typing import Dict
from sqlalchemy.orm import Session

from app.models.infant import (
    Infant,
    InfantClinicalAssessment,
    InfantConsent,
    InfantDevelopmentRecord,
    InfantFollowup,
    InfantGrowthRecord,
    InfantMovementObservation,
    InfantMovementSession,
    InfantReferral,
    InfantScreeningFlag,
    InfantSessionShare,
)
from app.models.sports import (
    SportsGoal,
    SportsMetric,
    SportsObservation,
    SportsReview,
    SportsSession,
    SportsSessionShare,
)
from app.models.user import Notification, Role, User, UserProfile
from app.security.password import hash_password

DEMO_PASSWORD = "MovewiseDemo!2026"

ROLE_DEFINITIONS = [
    ("sports_user", "Sports User", "Athletes, students, and gym-goers performing sports movement analysis."),
    ("parent", "Parent", "Parents/guardians monitoring authorized infant development."),
    ("sports_physio", "Sports Physiotherapist", "Physiotherapists reviewing explicitly shared sports sessions."),
    ("infant_clinician", "Infant Clinician", "Paediatric clinicians reviewing authorized infant records."),
    ("admin", "Administrator", "Platform administrators with controlled access and audit oversight."),
]


def ensure_roles(db: Session) -> Dict[str, Role]:
    role_map: Dict[str, Role] = {}
    for name, display_name, desc in ROLE_DEFINITIONS:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, display_name=display_name, description=desc)
            db.add(role)
            db.flush()
        role_map[name] = role
    db.commit()
    return role_map


def seed_demo_data(db: Session, force_reset: bool = False) -> Dict[str, str]:
    """Create roles and clearly labelled synthetic demo accounts + sample records."""
    roles = ensure_roles(db)

    if force_reset:
        # Delete only synthetic demo users (cascade deletes their synthetic sessions/infants)
        demo_users = db.query(User).filter(User.is_demo == True).all()  # noqa: E712
        for u in demo_users:
            db.delete(u)
        db.commit()

    demo_specs = [
        {
            "email": "athlete.demo@movewise-demo.org",
            "role": "sports_user",
            "full_name": "Alex Rivera (Demo Athlete)",
            "preferred_module": "sports",
            "organization": "University Track Club (Synthetic Demo)",
            "credentials": None,
        },
        {
            "email": "physio.demo@movewise-demo.org",
            "role": "sports_physio",
            "full_name": "Dr. Maya Lin, PT (Demo Physio)",
            "preferred_module": "sports",
            "organization": "MoveWell Sports Rehab (Synthetic Demo)",
            "credentials": "DPT, Sports Biomechanics",
        },
        {
            "email": "parent.demo@movewise-demo.org",
            "role": "parent",
            "full_name": "Priya Nair (Demo Parent)",
            "preferred_module": "infant",
            "organization": None,
            "credentials": None,
        },
        {
            "email": "clinician.demo@movewise-demo.org",
            "role": "infant_clinician",
            "full_name": "Dr. Samuel Okafor, MD (Demo Paediatrician)",
            "preferred_module": "infant",
            "organization": "Child Development Clinic (Synthetic Demo)",
            "credentials": "MD, Paediatric Neurodevelopment",
        },
        {
            "email": "admin.demo@movewise-demo.org",
            "role": "admin",
            "full_name": "Jordan Vance (Demo Admin)",
            "preferred_module": "auto",
            "organization": "MOVEWISE Platform Operations",
            "credentials": "System Administrator",
        },
    ]

    users_by_role: Dict[str, User] = {}
    pw_hash = hash_password(DEMO_PASSWORD)

    for spec in demo_specs:
        existing = db.query(User).filter(User.email == spec["email"]).first()
        if existing:
            users_by_role[spec["role"]] = existing
            continue
        u = User(
            email=spec["email"],
            password_hash=pw_hash,
            role_id=roles[spec["role"]].id,
            is_active=True,
            is_demo=True,
            onboarding_completed=True,
        )
        db.add(u)
        db.flush()
        db.add(
            UserProfile(
                user_id=u.id,
                full_name=spec["full_name"],
                organization=spec["organization"],
                credentials=spec["credentials"],
                preferred_module=spec["preferred_module"],
                bio="Synthetic demo account for exploring MOVEWISE workflows.",
                allow_local_analytics=True,
                allow_video_retention=False,
            )
        )
        users_by_role[spec["role"]] = u

    db.commit()

    athlete = users_by_role["sports_user"]
    physio = users_by_role["sports_physio"]
    parent = users_by_role["parent"]
    clinician = users_by_role["infant_clinician"]

    # Seed synthetic Sports sessions if athlete has none
    if db.query(SportsSession).filter(SportsSession.user_id == athlete.id).count() == 0:
        now = datetime.now(timezone.utc)
        s1 = SportsSession(
            user_id=athlete.id,
            exercise_slug="squat",
            camera_view="front",
            status="completed",
            quality_score=84.5,
            quality_label="good",
            rep_count=5,
            rep_counting_reliable=True,
            duration_seconds=18.0,
            frames_analyzed=120,
            valid_pose_frames=108,
            summary_text="[SYNTHETIC DEMO DATA] Squat session with slight medial knee narrowing across 5 reps.",
            correction_cues=["Press knees softly outward to track over mid-foot.", "Control descent tempo (2-3s)."],
            key_frames=[{"label": "Rep 1 Peak Depth", "frame_index": 24, "knee_angle_deg": 94.2}],
            quality_details={"accepted": True, "avg_visibility": 0.86, "synthetic_demo": True},
            video_retained=False,
            is_synthetic=True,
            created_at=now - timedelta(days=7),
        )
        db.add(s1)
        db.flush()
        db.add_all([
            SportsMetric(session_id=s1.id, metric_key="min_knee_angle_deg", label="Peak Knee Flexion Angle", value=94.2, unit="deg", confidence=0.86, is_measurable=True, interpretation="Near parallel squat depth."),
            SportsMetric(session_id=s1.id, metric_key="knee_ankle_width_ratio", label="Knee-to-Ankle Width Ratio", value=0.79, unit="ratio", confidence=0.86, is_measurable=True, interpretation="Slightly below 0.82 inward-tracking threshold."),
            SportsMetric(session_id=s1.id, metric_key="left_right_symmetry_diff_deg", label="Left-Right Knee Angle Difference", value=5.4, unit="deg", confidence=0.86, is_measurable=True, interpretation="Mild bilateral symmetry delta."),
        ])
        db.add(
            SportsObservation(
                session_id=s1.id,
                category="Knee Alignment",
                severity="attention",
                finding="[Synthetic Demo] Mild inward knee narrowing observed during descent.",
                measured_evidence="Knee-to-ankle width ratio averaged 0.79 across front-view frames.",
                explanation="Ratio below 0.82 suggests knees drifted inward relative to ankles.",
                correction_cue="Gently press knees outward over mid-foot.",
                confidence=0.86,
                recommend_physio_review=True,
            )
        )

        s2 = SportsSession(
            user_id=athlete.id,
            exercise_slug="squat",
            camera_view="front",
            status="completed",
            quality_score=89.0,
            quality_label="good",
            rep_count=5,
            rep_counting_reliable=True,
            duration_seconds=19.5,
            frames_analyzed=130,
            valid_pose_frames=122,
            summary_text="[SYNTHETIC DEMO DATA] Follow-up squat session showing improved knee-to-ankle alignment.",
            correction_cues=["Maintain even foot pressure.", "Continue steady 2-second lowering."],
            key_frames=[{"label": "Rep 1 Peak Depth", "frame_index": 26, "knee_angle_deg": 91.5}],
            quality_details={"accepted": True, "avg_visibility": 0.90, "synthetic_demo": True},
            video_retained=False,
            is_synthetic=True,
            created_at=now - timedelta(days=1),
        )
        db.add(s2)
        db.flush()
        db.add_all([
            SportsMetric(session_id=s2.id, metric_key="min_knee_angle_deg", label="Peak Knee Flexion Angle", value=91.5, unit="deg", confidence=0.90, is_measurable=True, interpretation="Consistent parallel squat depth."),
            SportsMetric(session_id=s2.id, metric_key="knee_ankle_width_ratio", label="Knee-to-Ankle Width Ratio", value=0.91, unit="ratio", confidence=0.90, is_measurable=True, interpretation="Knees stayed well aligned over feet."),
            SportsMetric(session_id=s2.id, metric_key="left_right_symmetry_diff_deg", label="Left-Right Knee Angle Difference", value=3.1, unit="deg", confidence=0.90, is_measurable=True, interpretation="Balanced bilateral tracking."),
        ])
        db.add(
            SportsObservation(
                session_id=s2.id,
                category="Knee Alignment",
                severity="info",
                finding="[Synthetic Demo] Knees maintained stable frontal alignment over stance width.",
                measured_evidence="Knee-to-ankle width ratio improved to 0.91.",
                explanation="Demonstrates improved knee tracking compared with prior session.",
                correction_cue="Maintain current stance and tempo.",
                confidence=0.90,
                recommend_physio_review=False,
            )
        )

        # Share session 1 explicitly with demo physio + add review
        db.add(
            SportsSessionShare(
                session_id=s1.id,
                owner_user_id=athlete.id,
                physio_user_id=physio.id,
                explicit_permission=True,
                user_note="[Synthetic Demo] Please check knee alignment on my earlier squat set.",
                is_revoked=False,
            )
        )
        db.add(
            SportsReview(
                session_id=s1.id,
                physio_user_id=physio.id,
                review_status="reviewed",
                professional_notes="[SYNTHETIC DEMO NOTE] Mild dynamic valgus pattern observed in front-view squat; no pain reported.",
                user_feedback="Nice depth control! Practice 2 sets of slow tempo squats focusing on tripod foot pressure and re-assess next week.",
                recommended_cues=["Tripod foot pressure", "Slow 3-second eccentric descent"],
            )
        )
        db.add(
            SportsGoal(
                user_id=athlete.id,
                exercise_slug="squat",
                title="Keep knee-to-ankle ratio >= 0.88 across 5 reps",
                target_metric_key="knee_ankle_width_ratio",
                target_description="Maintain steady outward knee tracking throughout squat descent.",
                status="achieved",
            )
        )
        db.add(
            Notification(
                user_id=athlete.id,
                module="sports",
                category="physio_feedback",
                title="[Demo] Physiotherapist Review Received",
                message="Dr. Maya Lin reviewed your synthetic demo squat session.",
                link=f"/sports/sessions/{s1.id}",
                is_synthetic=True,
            )
        )

    # Seed synthetic Infant profile if parent has none
    if db.query(Infant).filter(Infant.parent_user_id == parent.id).count() == 0:
        today = date.today()
        dob = today - timedelta(days=155)  # ~5.1 months chronological; 34w preterm -> ~3.7m corrected
        infant = Infant(
            parent_user_id=parent.id,
            first_name="Aarav (Synthetic Demo)",
            date_of_birth=dob,
            sex="male",
            gestational_age_weeks=34,
            gestational_age_days=2,
            birth_weight_grams=2150,
            birth_history_notes="[SYNTHETIC DEMO RECORD] Born at 34w2d; uneventful NICU stay for feeding support.",
            is_synthetic=True,
        )
        db.add(infant)
        db.flush()

        for ctype, granted in [("camera_recording", True), ("video_retention", False), ("clinician_sharing", True)]:
            db.add(
                InfantConsent(
                    infant_id=infant.id,
                    parent_user_id=parent.id,
                    consent_type=ctype,
                    granted=granted,
                    granted_at=datetime.now(timezone.utc) if granted else None,
                )
            )

        db.add(
            InfantSessionShare(
                infant_id=infant.id,
                parent_user_id=parent.id,
                clinician_user_id=clinician.id,
                include_videos=False,
                is_revoked=False,
            )
        )

        # Growth records
        for offset_days, wt, ln, hc in [
            (140, 2.45, 46.0, 32.1),
            (95, 3.85, 52.5, 35.4),
            (45, 5.20, 58.0, 38.2),
            (5, 6.15, 62.0, 40.1),
        ]:
            m_date = today - timedelta(days=offset_days)
            db.add(
                InfantGrowthRecord(
                    infant_id=infant.id,
                    created_by_user_id=parent.id,
                    measured_date=m_date,
                    weight_kg=wt,
                    length_cm=ln,
                    head_circumference_cm=hc,
                    corrected_age_months=round(max(0.0, (155 - offset_days - 40) / 30.4375), 2),
                    notes="[Synthetic Demo] Routine well-baby growth check.",
                    is_synthetic=True,
                )
            )

        # Development records
        db.add_all([
            InfantDevelopmentRecord(
                infant_id=infant.id,
                created_by_user_id=parent.id,
                source_type="parent_entered",
                record_type="milestone",
                domain="gross_motor",
                title="Holds head up briefly during supervised tummy time",
                status="observed",
                reference_criterion="2-month milestone",
                reference_source="CDC Learn the Signs. Act Early. (2022)",
                corrected_age_months=1.9,
                chronological_age_months=3.2,
                notes="[Synthetic Demo] Lifting chin ~45 degrees on playmat.",
                recorded_date=today - timedelta(days=55),
                is_synthetic=True,
            ),
            InfantDevelopmentRecord(
                infant_id=infant.id,
                created_by_user_id=parent.id,
                source_type="parent_entered",
                record_type="parent_observation",
                domain="gross_motor",
                title="Preference for kicking right leg more frequently than left",
                status="concern_noted",
                reference_criterion="Symmetric limb kicks",
                reference_source="WHO/AAP Neuromotor Surveillance Guidance",
                corrected_age_months=3.4,
                chronological_age_months=4.7,
                notes="[Synthetic Demo] Noticed during diaper changes across two weeks.",
                recorded_date=today - timedelta(days=12),
                is_synthetic=True,
            ),
        ])

        # Two synthetic movement sessions showing repeated asymmetry
        ms1 = InfantMovementSession(
            infant_id=infant.id,
            recorded_by_user_id=parent.id,
            consent_verified=True,
            posture_context="supine_awake",
            duration_seconds=20.0,
            frames_analyzed=100,
            reliable_frames=78,
            pose_model_used="MediaPipe PoseLandmarker (adult-trained; infant suitability-gated)",
            suitability_status="reliable_partial",
            quality_score=78.0,
            visibility_report={"total_frames": 100, "reliable_frames": 78, "avg_visibility": 0.78},
            measurements_json={
                "left_limb_activity_index": 3.1,
                "right_limb_activity_index": 5.4,
                "left_right_asymmetry_pct": 27.1,
                "movement_variability_sd": 0.032,
                "active_movement_frame_ratio": 0.68,
            },
            summary_text="[SYNTHETIC DEMO] Supine awake movement session with 27.1% left-right limb activity difference.",
            video_retained=False,
            corrected_age_months=3.2,
            is_synthetic=True,
            created_at=datetime.now(timezone.utc) - timedelta(days=14),
        )
        ms2 = InfantMovementSession(
            infant_id=infant.id,
            recorded_by_user_id=parent.id,
            consent_verified=True,
            posture_context="supine_awake",
            duration_seconds=22.0,
            frames_analyzed=110,
            reliable_frames=88,
            pose_model_used="MediaPipe PoseLandmarker (adult-trained; infant suitability-gated)",
            suitability_status="reliable_partial",
            quality_score=80.0,
            visibility_report={"total_frames": 110, "reliable_frames": 88, "avg_visibility": 0.80},
            measurements_json={
                "left_limb_activity_index": 2.9,
                "right_limb_activity_index": 5.2,
                "left_right_asymmetry_pct": 28.4,
                "movement_variability_sd": 0.029,
                "active_movement_frame_ratio": 0.65,
            },
            summary_text="[SYNTHETIC DEMO] Follow-up supine session showing repeated 28.4% left-right limb activity difference.",
            video_retained=False,
            corrected_age_months=3.6,
            is_synthetic=True,
            created_at=datetime.now(timezone.utc) - timedelta(days=3),
        )
        db.add_all([ms1, ms2])
        db.flush()

        db.add(
            InfantMovementObservation(
                session_id=ms2.id,
                source_type="ai_observation",
                domain="symmetry",
                observation_text="[Synthetic Demo] Noticeable left-right limb activity difference (28.4%).",
                supporting_metrics={"left_right_asymmetry_pct": 28.4},
                confidence_note="Experimental 2D landmark tracking (synthetic demo sample).",
                limitation_note="Not a clinical diagnosis; requires paediatric review.",
            )
        )

        db.add(
            InfantScreeningFlag(
                infant_id=infant.id,
                flag_code="REPEATED_LIMB_ASYMMETRY",
                severity="clinician_review_suggested",
                title="[Synthetic Demo] Repeated Left-Right Limb Activity Asymmetry Across Sessions",
                what_observed="Left-right limb activity asymmetry >=25% appeared in 2 synthetic demo sessions (27.1%, 28.4%).",
                contributing_records=[f"Movement session #{ms1.id}", f"Movement session #{ms2.id}"],
                contributing_dates=[ms1.created_at.date().isoformat(), ms2.created_at.date().isoformat()],
                supporting_evidence="Persistent asymmetry across dates combined with parent-noted right-leg preference.",
                confidence_note="Moderate experimental tracking confidence (synthetic demo data).",
                data_quality_limitations="Experimental adult-trained 2D pose model; cannot diagnose or rule out cerebral palsy.",
                why_review_appropriate="Paediatric clinician examination can assess tone, posture, and symmetric motor repertoire.",
                status="open",
                is_synthetic=True,
            )
        )

        db.add(
            InfantClinicalAssessment(
                infant_id=infant.id,
                clinician_user_id=clinician.id,
                assessment_type="neurodevelopmental_review",
                review_status="follow_up_scheduled",
                clinical_notes="[SYNTHETIC DEMO CLINICIAN NOTE] Preterm 34w2d infant with parent-noted limb preference. Scheduled in-person neuromotor exam.",
                clinician_conclusion="Synthetic demo assessment: in-person tone & symmetry evaluation planned; no diagnosis made from video.",
                parent_summary="Thank you for logging these observations. Let's check Aarav's symmetry in clinic next week and try gentle bilateral play.",
                source_type="clinician_entered",
                is_synthetic=True,
            )
        )
        db.add(
            InfantReferral(
                infant_id=infant.id,
                clinician_user_id=clinician.id,
                specialty="Early Intervention Physiotherapy",
                urgency="priority",
                reason="[SYNTHETIC DEMO] Evaluate mild persistent left-right kicking asymmetry in preterm infant.",
                status="scheduled",
                provider_name="Regional Paediatric Therapy Center (Demo)",
                is_synthetic=True,
            )
        )
        db.add(
            InfantFollowup(
                infant_id=infant.id,
                assigned_by_user_id=clinician.id,
                title="[Synthetic Demo] 4-Month Corrected Age Neuromotor Check",
                due_date=today + timedelta(days=10),
                status="scheduled",
                instructions="Bring updated tummy-time notes and growth measurements.",
                is_synthetic=True,
            )
        )
        db.add(
            Notification(
                user_id=parent.id,
                module="infant",
                category="clinician_feedback",
                title="[Demo] Clinician Developmental Note Added",
                message="Dr. Samuel Okafor added a synthetic demo follow-up plan for Aarav.",
                link=f"/infant/profiles/{infant.id}",
                is_synthetic=True,
            )
        )

    db.commit()
    return {"status": "seeded", "demo_password": DEMO_PASSWORD}
