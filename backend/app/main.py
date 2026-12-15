"""MOVEWISE FastAPI Application Entrypoint."""
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.auth.dependencies import ROLE_ADMIN, get_current_user, require_roles
from app.config import settings
from app.database.base import Base
from app.database.seed import seed_demo_data
from app.database.session import SessionLocal, engine, get_db
from app.models import *  # noqa: F401, F403
from app.models.user import User
from app.routers import assistant, auth, notifications, privacy, users
from app.routers.infants import (
    infants_clinical_router,
    infants_dev_router,
    infants_followups_router,
    infants_growth_router,
    infants_movement_router,
    infants_referrals_router,
    infants_router,
    infants_screening_router,
)
from app.routers.sports import (
    sports_analysis_router,
    sports_progress_router,
    sports_reviews_router,
    sports_router,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db, force_reset=False)
    finally:
        db.close()
    yield


app = FastAPI(
    title="MOVEWISE API",
    description=(
        "Unified AI-powered movement intelligence platform with strictly separated "
        "Sports Movement Analysis and Infant Development Monitoring modules."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(assistant.router)
app.include_router(notifications.router)
app.include_router(privacy.router)

# Sports routers
app.include_router(sports_router)
app.include_router(sports_analysis_router)
app.include_router(sports_progress_router)
app.include_router(sports_reviews_router)

# Infant routers
app.include_router(infants_router)
app.include_router(infants_dev_router)
app.include_router(infants_growth_router)
app.include_router(infants_movement_router)
app.include_router(infants_screening_router)
app.include_router(infants_clinical_router)
app.include_router(infants_referrals_router)
app.include_router(infants_followups_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "llm_provider": settings.LLM_PROVIDER,
    }


@app.get("/demo/accounts", tags=["Demo"])
def list_demo_accounts():
    """Return clearly labelled synthetic demo account credentials for testing."""
    return {
        "warning": "All demo data is synthetic and strictly for functional evaluation.",
        "password": "MovewiseDemo!2026",
        "accounts": [
            {"role": "sports_user", "label": "Sports User", "email": "athlete.demo@movewise-demo.org"},
            {"role": "sports_physio", "label": "Sports Physiotherapist", "email": "physio.demo@movewise-demo.org"},
            {"role": "parent", "label": "Parent", "email": "parent.demo@movewise-demo.org"},
            {"role": "infant_clinician", "label": "Infant Clinician", "email": "clinician.demo@movewise-demo.org"},
            {"role": "admin", "label": "Administrator", "email": "admin.demo@movewise-demo.org"},
        ],
    }


@app.post("/demo/reset", tags=["Demo"])
def reset_demo_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow an admin or demo account to reset synthetic demo records cleanly."""
    if not current_user.is_demo and current_user.role.name != ROLE_ADMIN:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only demo accounts or administrators can reset synthetic demo data.",
        )
    res = seed_demo_data(db, force_reset=True)
    return {"message": "Synthetic demo data reset cleanly.", **res}
