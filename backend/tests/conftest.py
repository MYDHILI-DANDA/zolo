"""Pytest fixtures for MOVEWISE backend test suite."""
import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///./test_movewise.db"
os.environ["PRIVATE_MEDIA_DIR"] = "./test_private_media"
os.environ["LLM_PROVIDER"] = "none"

from app.database.base import Base
from app.database.seed import seed_demo_data
from app.database.session import engine as app_engine, get_db
from app.main import app


TEST_DB_URL = "sqlite:///./test_movewise.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, future=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        seed_demo_data(db, force_reset=False)
    finally:
        db.close()
    yield
    test_engine.dispose()
    app_engine.dispose()
    db_file = Path("./test_movewise.db")
    if db_file.exists():
        try:
            db_file.unlink()
        except PermissionError:
            pass


@pytest.fixture()
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def auth_headers(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_pose_frames(
    count: int = 24,
    visibility: float = 0.92,
    squat_cycle: bool = True,
    lunge_mode: bool = False,
    pushup_mode: bool = False,
) -> list:
    """Construct realistic 33-point MediaPipe Pose landmark frames for deterministic unit testing."""
    import math
    frames = []
    for i in range(count):
        lms = [{"x": 0.5, "y": 0.5, "z": 0.0, "visibility": visibility} for _ in range(33)]
        phase = math.sin((i / max(1, count - 1)) * math.pi * 2)  # -1..1
        depth = (phase + 1) / 2.0  # 0..1

        if pushup_mode:
            # Side-view horizontal pushup: shoulder(11) -> elbow(13) -> wrist(15), hip(23) -> ankle(27)
            lms[11] = {"x": 0.30, "y": 0.45 + 0.12 * depth, "z": 0.0, "visibility": visibility}
            lms[13] = {"x": 0.30 - 0.06 * depth, "y": 0.62, "z": 0.0, "visibility": visibility}
            lms[15] = {"x": 0.30, "y": 0.78, "z": 0.0, "visibility": visibility}
            lms[23] = {"x": 0.55, "y": 0.47 + 0.10 * depth, "z": 0.0, "visibility": visibility}
            lms[27] = {"x": 0.80, "y": 0.50, "z": 0.0, "visibility": visibility}
            lms[12] = {"x": 0.31, "y": 0.45 + 0.12 * depth, "z": 0.0, "visibility": visibility}
            lms[14] = {"x": 0.31 - 0.06 * depth, "y": 0.62, "z": 0.0, "visibility": visibility}
            lms[16] = {"x": 0.31, "y": 0.78, "z": 0.0, "visibility": visibility}
            lms[24] = {"x": 0.56, "y": 0.47 + 0.10 * depth, "z": 0.0, "visibility": visibility}
            lms[28] = {"x": 0.81, "y": 0.50, "z": 0.0, "visibility": visibility}
        elif lunge_mode:
            lms[11] = {"x": 0.43, "y": 0.25 + 0.08 * depth, "z": 0.0, "visibility": visibility}
            lms[12] = {"x": 0.57, "y": 0.25 + 0.08 * depth, "z": 0.0, "visibility": visibility}
            lms[23] = {"x": 0.44, "y": 0.50 + 0.12 * depth, "z": 0.0, "visibility": visibility}
            lms[24] = {"x": 0.56, "y": 0.50 + 0.12 * depth, "z": 0.0, "visibility": visibility}
            lms[25] = {"x": 0.43, "y": 0.68, "z": 0.0, "visibility": visibility}
            lms[26] = {"x": 0.57, "y": 0.72, "z": 0.0, "visibility": visibility}
            lms[27] = {"x": 0.43, "y": 0.88, "z": 0.0, "visibility": visibility}
            lms[28] = {"x": 0.57, "y": 0.88, "z": 0.0, "visibility": visibility}
        else:
            # Front/side squat
            hip_drop = 0.18 * depth if squat_cycle else 0.02
            lms[11] = {"x": 0.42, "y": 0.22 + hip_drop * 0.7, "z": 0.0, "visibility": visibility}
            lms[12] = {"x": 0.58, "y": 0.22 + hip_drop * 0.7, "z": 0.0, "visibility": visibility}
            lms[23] = {"x": 0.43, "y": 0.50 + hip_drop, "z": 0.0, "visibility": visibility}
            lms[24] = {"x": 0.57, "y": 0.50 + hip_drop, "z": 0.0, "visibility": visibility}
            lms[25] = {"x": 0.41, "y": 0.69 + hip_drop * 0.2, "z": 0.0, "visibility": visibility}
            lms[26] = {"x": 0.59, "y": 0.69 + hip_drop * 0.2, "z": 0.0, "visibility": visibility}
            lms[27] = {"x": 0.41, "y": 0.89, "z": 0.0, "visibility": visibility}
            lms[28] = {"x": 0.59, "y": 0.89, "z": 0.0, "visibility": visibility}
        frames.append({"t": round(i * 0.15, 2), "landmarks": lms})
    return frames
