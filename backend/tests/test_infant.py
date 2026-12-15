"""Infant Development Monitoring tests."""
from datetime import date, timedelta
from app.database.seed import DEMO_PASSWORD
from tests.conftest import auth_headers, make_pose_frames


def test_infant_end_to_end_and_safety_gates(client):
    # Register a new parent
    reg = client.post(
        "/auth/register",
        json={
            "email": "parent.new@movewise-test.org",
            "password": "ParentPass123",
            "full_name": "New Parent",
            "role": "parent",
        },
    )
    assert reg.status_code == 201
    parent_hdrs = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    clin_hdrs = auth_headers(client, "clinician.demo@movewise-demo.org", DEMO_PASSWORD)

    # Create infant profile (34w preterm)
    dob = (date.today() - timedelta(days=150)).isoformat()
    inf_resp = client.post(
        "/infants",
        headers=parent_hdrs,
        json={
            "first_name": "Leo",
            "date_of_birth": dob,
            "sex": "male",
            "gestational_age_weeks": 34,
            "gestational_age_days": 0,
            "birth_weight_grams": 2100,
        },
    )
    assert inf_resp.status_code == 201, inf_resp.text
    infant_id = inf_resp.json()["id"]
    assert inf_resp.json()["correction_applied"] is True

    # Camera submission blocked without explicit parental consent
    blocked_mov = client.post(
        "/infants/movement/submit",
        headers=parent_hdrs,
        json={
            "infant_id": infant_id,
            "consent_confirmed": True,
            "posture_context": "supine_awake",
            "duration_seconds": 10.0,
            "frames": make_pose_frames(20, visibility=0.88),
        },
    )
    assert blocked_mov.status_code == 403

    # Grant camera_recording consent
    consent_resp = client.put(
        f"/infants/{infant_id}/consents",
        headers=parent_hdrs,
        json={"consent_type": "camera_recording", "granted": True},
    )
    assert consent_resp.status_code == 200
    assert consent_resp.json()["granted"] is True

    # Submit low-visibility frames -> must return inconclusive (never fabricate)
    inc_mov = client.post(
        "/infants/movement/submit",
        headers=parent_hdrs,
        json={
            "infant_id": infant_id,
            "consent_confirmed": True,
            "posture_context": "supine_awake",
            "duration_seconds": 10.0,
            "lighting_score": 0.8,
            "frames": make_pose_frames(14, visibility=0.25),
        },
    )
    assert inc_mov.status_code == 201
    assert inc_mov.json()["suitability_status"] == "inconclusive"

    # Add developmental and growth records
    dev = client.post(
        "/infants/development",
        headers=parent_hdrs,
        json={
            "infant_id": infant_id,
            "record_type": "milestone",
            "domain": "gross_motor",
            "title": "Rolling tummy to back",
            "status": "not_yet_observed",
            "notes": "Still emerging",
        },
    )
    assert dev.status_code == 201

    growth = client.post(
        "/infants/growth",
        headers=parent_hdrs,
        json={
            "infant_id": infant_id,
            "weight_kg": 6.1,
            "length_cm": 61.5,
            "head_circumference_cm": 40.0,
        },
    )
    assert growth.status_code == 201

    # Run longitudinal screening
    flags = client.post(f"/infants/screening/{infant_id}/run", headers=parent_hdrs)
    assert flags.status_code == 200
    assert len(flags.json()) >= 1

    # Clinician blocked until parent explicitly shares
    assert client.get(f"/infants/{infant_id}", headers=clin_hdrs).status_code == 403

    clinicians = client.get("/users/specialists/infant-clinicians", headers=parent_hdrs).json()
    clin_id = clinicians[0]["id"]
    share = client.post(
        f"/infants/{infant_id}/share",
        headers=parent_hdrs,
        json={"clinician_user_id": clin_id, "include_videos": False},
    )
    assert share.status_code == 200

    # Clinician can now review, create referral, and schedule follow-up
    ca = client.post(
        "/infants/clinical",
        headers=clin_hdrs,
        json={
            "infant_id": infant_id,
            "assessment_type": "developmental_review",
            "review_status": "reviewed",
            "clinical_notes": "Reviewed preterm corrected age and growth curve.",
            "clinician_conclusion": "Recommend routine physiotherapy check.",
            "parent_summary": "Growth is steady; we scheduled a gentle motor check.",
        },
    )
    assert ca.status_code == 201

    ref = client.post(
        "/infants/referrals",
        headers=clin_hdrs,
        json={
            "infant_id": infant_id,
            "specialty": "Early Intervention Physiotherapy",
            "urgency": "routine",
            "reason": "Preterm longitudinal follow-up",
        },
    )
    assert ref.status_code == 201

    fu = client.post(
        "/infants/followups",
        headers=clin_hdrs,
        json={
            "infant_id": infant_id,
            "title": "6-Month Corrected Age Visit",
            "due_date": (date.today() + timedelta(days=30)).isoformat(),
            "instructions": "Log milestones beforehand",
        },
    )
    assert fu.status_code == 201
    fu_upd = client.patch(
        f"/infants/followups/{fu.json()['id']}",
        headers=parent_hdrs,
        json={"status": "completed"},
    )
    assert fu_upd.status_code == 200
    assert fu_upd.json()["status"] == "completed"
