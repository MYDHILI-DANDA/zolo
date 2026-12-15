"""Sports Movement Analysis tests."""
from app.database.seed import DEMO_PASSWORD
from tests.conftest import auth_headers, make_pose_frames


def test_sports_exercises_and_analyses(client):
    athlete_hdrs = auth_headers(client, "athlete.demo@movewise-demo.org", DEMO_PASSWORD)
    physio_hdrs = auth_headers(client, "physio.demo@movewise-demo.org", DEMO_PASSWORD)

    ex_resp = client.get("/sports/exercises")
    assert ex_resp.status_code == 200
    assert {e["slug"] for e in ex_resp.json()} == {"squat", "lunge", "pushup"}

    # Squat analysis
    sq = client.post(
        "/sports/analysis/submit",
        headers=athlete_hdrs,
        json={
            "exercise_slug": "squat",
            "camera_view": "front",
            "duration_seconds": 6.0,
            "lighting_score": 0.85,
            "frames": make_pose_frames(24, visibility=0.92),
        },
    )
    assert sq.status_code == 201, sq.text
    sq_data = sq.json()
    assert sq_data["status"] == "completed"
    assert len(sq_data["metrics"]) >= 4

    # Lunge analysis
    lg = client.post(
        "/sports/analysis/submit",
        headers=athlete_hdrs,
        json={
            "exercise_slug": "lunge",
            "camera_view": "front",
            "duration_seconds": 6.0,
            "lighting_score": 0.85,
            "frames": make_pose_frames(24, visibility=0.90, lunge_mode=True),
        },
    )
    assert lg.status_code == 201
    assert lg.json()["status"] == "completed"

    # Push-up analysis
    pu = client.post(
        "/sports/analysis/submit",
        headers=athlete_hdrs,
        json={
            "exercise_slug": "pushup",
            "camera_view": "side",
            "duration_seconds": 6.0,
            "lighting_score": 0.85,
            "frames": make_pose_frames(24, visibility=0.90, pushup_mode=True),
        },
    )
    assert pu.status_code == 201
    assert pu.json()["status"] == "completed"

    # Poor lighting & low visibility rejection
    poor_light = client.post(
        "/sports/analysis/submit",
        headers=athlete_hdrs,
        json={
            "exercise_slug": "squat",
            "camera_view": "front",
            "duration_seconds": 4.0,
            "lighting_score": 0.12,
            "frames": make_pose_frames(15, visibility=0.9),
        },
    )
    assert poor_light.status_code == 201
    assert poor_light.json()["status"] == "rejected_low_quality"
    assert poor_light.json()["metrics"] == []

    low_vis = client.post(
        "/sports/analysis/submit",
        headers=athlete_hdrs,
        json={
            "exercise_slug": "squat",
            "camera_view": "front",
            "duration_seconds": 4.0,
            "lighting_score": 0.85,
            "frames": make_pose_frames(15, visibility=0.20),
        },
    )
    assert low_vis.status_code == 201
    assert low_vis.json()["status"] == "rejected_low_quality"

    # Progress comparison
    prog = client.get("/sports/progress/summary", headers=athlete_hdrs)
    assert prog.status_code == 200
    assert prog.json()["completed_sessions"] >= 3

    # Physio sharing requires explicit permission & allows physio review
    physios = client.get("/users/specialists/physios", headers=athlete_hdrs).json()
    physio_id = physios[0]["id"]
    session_id = sq_data["id"]

    # Before sharing, physio is denied
    assert client.get(f"/sports/sessions/{session_id}", headers=physio_hdrs).status_code == 403

    # Explicit permission false rejected
    bad_share = client.post(
        f"/sports/sessions/{session_id}/share",
        headers=athlete_hdrs,
        json={"physio_user_id": physio_id, "explicit_permission": False},
    )
    assert bad_share.status_code == 400

    # Share with explicit permission
    good_share = client.post(
        f"/sports/sessions/{session_id}/share",
        headers=athlete_hdrs,
        json={"physio_user_id": physio_id, "explicit_permission": True, "user_note": "Check knee alignment"},
    )
    assert good_share.status_code == 200

    # Physio can now review
    rev = client.post(
        f"/sports/reviews/{session_id}",
        headers=physio_hdrs,
        json={
            "review_status": "reviewed",
            "professional_notes": "Clean frontal knee tracking.",
            "user_feedback": "Keep up the controlled tempo.",
            "recommended_cues": ["Even tripod foot load"],
        },
    )
    assert rev.status_code == 201
    assert rev.json()["review_status"] == "reviewed"
