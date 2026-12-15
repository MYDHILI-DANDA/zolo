# MOVEWISE Architecture

## Overview

MOVEWISE is built as a single unified platform with strict logical and data separation between **Sports Movement Analysis** and **Infant Development Monitoring**:

- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons, and `@mediapipe/tasks-vision` (`PoseLandmarker`).
- **Backend (`backend/`)**: Python FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic migrations, bcrypt password hashing, JWT authentication with `token_version` revocation.
- **Database**: PostgreSQL (via `docker-compose.yml` or `DATABASE_URL`) with SQLite (`sqlite:///./movewise_dev.db`) local development fallback.

## Module Isolation

1. **Database Tables**: Shared tables (`roles`, `users`, `user_profiles`, `notifications`, `audit_logs`, `chat_messages`) are separated from `sports_*` tables and `infant_*` tables with zero cross-module foreign keys.
2. **RBAC & Ownership**:
   - `sports_user`: owns sports sessions and goals; shares explicitly with `sports_physio`.
   - `sports_physio`: sees only sessions with non-revoked `SportsSessionShare` (`explicit_permission=True`).
   - `parent`: owns infant profiles, consents, developmental/growth records, and camera submissions.
   - `infant_clinician`: sees only infants with active `InfantSessionShare`; only clinicians can enter `InfantClinicalAssessment` and `InfantReferral` records.
   - `admin`: controlled administrative oversight and audit log inspection.
3. **AI Assistant Context Isolation**: `/assistant/chat` validates role permissions and keeps `module_context="sports"` and `module_context="infant"` histories and context builders strictly separated.
