"""Context-isolated MOVEWISE AI Assistant service with optional LLM and transparent rule-based fallback."""
from typing import Any, Dict, List, Optional, Tuple
import httpx
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models.infant import (
    Infant,
    InfantClinicalAssessment,
    InfantDevelopmentRecord,
    InfantFollowup,
    InfantMovementSession,
    InfantScreeningFlag,
    InfantSessionShare,
)
from app.models.sports import SportsSession
from app.models.user import User
from app.sports.library import EXERCISES


SPORTS_SUGGESTED_QUESTIONS = [
    "What did my latest squat or exercise session measure?",
    "How can I improve knee alignment safely?",
    "How has my movement progress changed over recent sessions?",
    "When should I share a session with a sports physiotherapist?",
]

INFANT_SUGGESTED_QUESTIONS = [
    "What do the current screening flags and data limitations mean?",
    "Why was a movement recording marked inconclusive?",
    "What questions should I prepare for our paediatrician follow-up?",
    "How does corrected age work for preterm infants?",
]


def _build_sports_context_summary(user: User, db: Session, session_id: Optional[int]) -> str:
    q = (
        db.query(SportsSession)
        .options(joinedload(SportsSession.metrics), joinedload(SportsSession.observations))
        .filter(SportsSession.user_id == user.id)
    )
    if session_id:
        target = q.filter(SportsSession.id == session_id).first()
    else:
        target = q.order_by(SportsSession.created_at.desc()).first()

    total_count = db.query(SportsSession).filter(SportsSession.user_id == user.id).count()
    if not target:
        return f"User has {total_count} saved sports sessions. No completed session selected yet."

    metrics_str = ", ".join(
        f"{m.label}: {m.value} {m.unit}" for m in target.metrics if m.is_measurable and m.value is not None
    ) or "none measurable"
    obs_str = "; ".join(f"[{o.severity}] {o.finding}" for o in target.observations) or "none"
    return (
        f"Total sports sessions: {total_count}. Latest/selected session #{target.id}: "
        f"exercise={target.exercise_slug}, status={target.status}, quality={target.quality_score}% ({target.quality_label}), "
        f"reps={target.rep_count if target.rep_counting_reliable else 'not reliably counted'}. "
        f"Metrics: {metrics_str}. Observations: {obs_str}."
    )


def _build_infant_context_summary(user: User, db: Session, infant_id: Optional[int]) -> str:
    role = user.role.name if user.role else ""
    if role == "parent":
        infants = db.query(Infant).filter(Infant.parent_user_id == user.id).all()
    elif role == "infant_clinician":
        infants = (
            db.query(Infant)
            .join(InfantSessionShare)
            .filter(InfantSessionShare.clinician_user_id == user.id, InfantSessionShare.is_revoked == False)  # noqa: E712
            .all()
        )
    elif role == "admin":
        infants = db.query(Infant).limit(5).all()
    else:
        return "User role does not have authorized infant profiles."

    if not infants:
        return "No authorized infant profiles found."

    infant = next((i for i in infants if i.id == infant_id), infants[0]) if infant_id else infants[0]
    flags = db.query(InfantScreeningFlag).filter(InfantScreeningFlag.infant_id == infant.id).all()
    movs = db.query(InfantMovementSession).filter(InfantMovementSession.infant_id == infant.id).order_by(InfantMovementSession.created_at.desc()).limit(3).all()
    followups = db.query(InfantFollowup).filter(InfantFollowup.infant_id == infant.id, InfantFollowup.status == "scheduled").all()
    devs = db.query(InfantDevelopmentRecord).filter(InfantDevelopmentRecord.infant_id == infant.id).count()
    clin_count = db.query(InfantClinicalAssessment).filter(InfantClinicalAssessment.infant_id == infant.id).count()

    flag_str = "; ".join(f"[{f.severity}] {f.title}" for f in flags[:4]) or "none"
    mov_str = ", ".join(f"#{m.id}({m.suitability_status}, q={m.quality_score}%)" for m in movs) or "none"
    fu_str = ", ".join(f"{fu.title} due {fu.due_date.isoformat()}" for fu in followups) or "none"
    return (
        f"Infant '{infant.first_name}' (#{infant.id}), GA={infant.gestational_age_weeks or 'term'}w, "
        f"dev_records={devs}, clinical_notes={clin_count}. "
        f"Recent movement sessions: {mov_str}. Screening flags: {flag_str}. Upcoming follow-ups: {fu_str}."
    )


def _rule_based_sports_reply(message: str, user: User, db: Session, session_id: Optional[int]) -> str:
    msg = message.lower()
    sessions = (
        db.query(SportsSession)
        .options(joinedload(SportsSession.metrics), joinedload(SportsSession.observations))
        .filter(SportsSession.user_id == user.id)
        .order_by(SportsSession.created_at.desc())
        .all()
    )
    target = next((s for s in sessions if s.id == session_id), sessions[0]) if (sessions and session_id) else (sessions[0] if sessions else None)

    parts: List[str] = [
        "**[Rule-Based Assistant — No External LLM Key Configured]**",
        "*(Sports Movement Context — General movement-quality information only; not a medical diagnosis.)*",
    ]

    if any(w in msg for w in ("squat", "lunge", "pushup", "push-up", "measure", "latest", "session", "observation")):
        if target:
            parts.append(
                f"Your {target.exercise_slug.upper()} session #{target.id} (quality: {target.quality_score}% — {target.quality_label}) "
                f"analyzed {target.valid_pose_frames}/{target.frames_analyzed} valid frames."
            )
            measurable = [m for m in target.metrics if m.is_measurable and m.value is not None]
            if measurable:
                lines = [f"- **{m.label}**: {m.value} {m.unit} *(confidence {m.confidence:.2f})* — {m.interpretation}" for m in measurable[:4]]
                parts.append("**Measured values:**\n" + "\n".join(lines))
            if target.observations:
                obs_lines = [f"- **{o.category}** ({o.severity}): {o.finding} Cue: *{o.correction_cue}*" for o in target.observations[:3]]
                parts.append("**Observations & cues:**\n" + "\n".join(obs_lines))
        else:
            parts.append("You have no recorded sports sessions yet. Open **Sports Movement -> Live Camera Studio** to record a Squat, Lunge, or Push-up.")

    if any(w in msg for w in ("knee", "alignment", "cue", "correct", "improve", "form")):
        for slug, ex in EXERCISES.items():
            if slug in msg:
                cues = "\n".join(f"- {c}" for c in ex["general_correction_guidance"][:3])
                parts.append(f"**Safe correction cues for {ex['name']}:**\n{cues}")
                break
        else:
            parts.append(
                "**General alignment cues:** Keep knees tracking smoothly over your mid-foot, maintain a steady 2–3 second lowering tempo, "
                "and keep your full body centered in even lighting."
            )

    if any(w in msg for w in ("progress", "history", "compare", "trend")):
        completed = [s for s in sessions if s.status == "completed"]
        parts.append(
            f"You have **{len(completed)}** completed sports session(s) and **{len(sessions) - len(completed)}** rejected low-quality attempt(s). "
            "Visit **Progress Analytics** to compare compatible metrics across attempts of the same exercise."
        )

    if any(w in msg for w in ("physio", "doctor", "pain", "share", "review")):
        parts.append(
            "If you experience joint pain, repeated asymmetry, or want expert feedback, use the **Share with Physiotherapist** button on any session. "
            "Nothing is shared without your explicit permission."
        )

    if len(parts) == 2:
        parts.append(_build_sports_context_summary(user, db, session_id))
        parts.append("Ask me about your squat/lunge/push-up measurements, correction cues, progress history, or sharing with a physiotherapist.")

    return "\n\n".join(parts)


def _rule_based_infant_reply(message: str, user: User, db: Session, infant_id: Optional[int]) -> str:
    msg = message.lower()
    summary = _build_infant_context_summary(user, db, infant_id)

    parts: List[str] = [
        "**[Rule-Based Assistant — No External LLM Key Configured]**",
        "*(Infant Development Context — Informational support only. This assistant cannot diagnose or rule out cerebral palsy and is not clinician-entered advice.)*",
    ]

    if any(w in msg for w in ("flag", "screen", "risk", "cp", "cerebral", "report")):
        parts.append(
            "Screening flags combine longitudinal developmental records, birth history, and multi-session movement trends. "
            "A flag is **not a diagnosis**—it highlights patterns worth discussing with your paediatrician or paediatric neurologist."
        )

    if any(w in msg for w in ("inconclusive", "quality", "video", "camera", "pose")):
        parts.append(
            "Infant movement clips are checked by a strict suitability gate because adult-trained pose models often miss infant limb landmarks. "
            "**Important:** An inconclusive video never proves normal development and should never delay an in-person clinical evaluation."
        )

    if any(w in msg for w in ("corrected", "preterm", "age", "milestone")):
        parts.append(
            "For infants born before 37 weeks gestation, MOVEWISE calculates **corrected age** up to 24 months by subtracting prematurity weeks from chronological age, "
            "aligned with AAP/CDC developmental surveillance guidance."
        )

    if any(w in msg for w in ("question", "clinician", "doctor", "follow", "referral")):
        parts.append(
            "**Questions you may wish to ask your clinician:**\n"
            "- Are these motor milestones progressing as expected for corrected age?\n"
            "- Would you like to review the longitudinal asymmetry/variability notes or schedule an early-intervention physiotherapy check?\n"
            "- What signs at home should prompt an earlier follow-up?"
        )

    parts.append(f"**Current Authorized Record Snapshot:** {summary}")
    return "\n\n".join(parts)


async def _call_configured_llm(system_prompt: str, user_prompt: str) -> Optional[str]:
    provider = settings.LLM_PROVIDER.lower().strip()
    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 500,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["choices"][0]["message"]["content"]
        except Exception:
            return None
    elif provider == "gemini" and settings.GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\nUser question: {user_prompt}"}]}]
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            return None
    return None


async def generate_assistant_reply(
    module_context: str,
    message: str,
    user: User,
    db: Session,
    context_ref_id: Optional[int] = None,
) -> Tuple[str, str, List[str]]:
    """Generate a context-isolated reply using configured LLM or transparent rule-based fallback."""
    if module_context == "sports":
        ctx_summary = _build_sports_context_summary(user, db, context_ref_id)
        system_prompt = (
            "You are MOVEWISE AI ASSISTANT in SPORTS MOVEMENT CONTEXT. "
            "Explain squat/lunge/pushup measurements, correction cues, and progress safely. "
            "NEVER diagnose injuries, NEVER invent injury probabilities, and NEVER reference infant data. "
            f"User context: {ctx_summary}"
        )
        llm_text = await _call_configured_llm(system_prompt, message)
        if llm_text:
            return llm_text, "llm", SPORTS_SUGGESTED_QUESTIONS
        return _rule_based_sports_reply(message, user, db, context_ref_id), "rule_fallback", SPORTS_SUGGESTED_QUESTIONS

    ctx_summary = _build_infant_context_summary(user, db, context_ref_id)
    system_prompt = (
        "You are MOVEWISE AI ASSISTANT in INFANT DEVELOPMENT CONTEXT. "
        "Explain developmental records, screening flags, inconclusive video limitations, and questions for clinicians. "
        "NEVER diagnose cerebral palsy, NEVER claim a video rules out CP, and distinguish AI observations from clinician advice. "
        f"Authorized infant context: {ctx_summary}"
    )
    llm_text = await _call_configured_llm(system_prompt, message)
    if llm_text:
        return llm_text, "llm", INFANT_SUGGESTED_QUESTIONS
    return _rule_based_infant_reply(message, user, db, context_ref_id), "rule_fallback", INFANT_SUGGESTED_QUESTIONS
