"""Private media storage helper (only stores video when explicit consent/retention enabled)."""
from pathlib import Path
from typing import Optional
import uuid
from fastapi import UploadFile, HTTPException, status
from app.config import settings

ALLOWED_VIDEO_EXTS = {".webm", ".mp4", ".mov"}


def save_private_video(
    file: UploadFile,
    module_prefix: str,
    owner_id: int,
) -> str:
    """Save an uploaded video to private non-public storage and return its relative key."""
    suffix = Path(file.filename or "recording.webm").suffix.lower()
    if suffix not in ALLOWED_VIDEO_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported video format. Allowed formats: .webm, .mp4, .mov.",
        )

    content = file.file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Video exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )

    subdir = settings.private_media_path / module_prefix / str(owner_id)
    subdir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{suffix}"
    target = subdir / filename
    target.write_bytes(content)
    return f"{module_prefix}/{owner_id}/{filename}"


def resolve_private_video(relative_key: Optional[str]) -> Optional[Path]:
    """Safely resolve a stored video key inside private media root."""
    if not relative_key:
        return None
    root = settings.private_media_path.resolve()
    candidate = (root / relative_key).resolve()
    if not str(candidate).startswith(str(root)) or not candidate.is_file():
        return None
    return candidate


def delete_private_video(relative_key: Optional[str]) -> bool:
    """Delete a stored video file if present."""
    path = resolve_private_video(relative_key)
    if path and path.exists():
        path.unlink()
        return True
    return False
