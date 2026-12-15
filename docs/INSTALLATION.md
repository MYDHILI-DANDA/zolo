# MOVEWISE Installation & Running Guide

## Prerequisites
- Python 3.11+ (tested on Python 3.13)
- Node.js 20+ and npm
- Optional: PostgreSQL 16 (or Docker Desktop for `docker-compose.yml`); SQLite works out-of-the-box for local development.

## 1. Environment Configuration
Copy `.env.example` to `.env` at the repository root (or inside `backend/`):
- Default `DATABASE_URL=sqlite:///./movewise_dev.db` works immediately without PostgreSQL.
- For PostgreSQL: `DATABASE_URL=postgresql+psycopg2://movewise:movewise_dev_password@localhost:5432/movewise`.
- Optional AI LLM: set `LLM_PROVIDER=openai` + `OPENAI_API_KEY=...` or `LLM_PROVIDER=gemini` + `GEMINI_API_KEY=...`. Leave `LLM_PROVIDER=none` to use the rule-based fallback.

## 2. Backend Setup & Run
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API docs available at `http://localhost:8000/docs`.

## 3. Frontend Setup & Run
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## 4. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker compose up --build
```
