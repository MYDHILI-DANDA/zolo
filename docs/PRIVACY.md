# MOVEWISE Privacy & Security

1. **Local Frame Processing**: MediaPipe Pose Landmarker runs inside the user's browser. Only numeric landmark coordinates and quality scores are sent to the backend for analysis by default.
2. **No Default Video Retention**: Raw videos are discarded in the browser unless the user explicitly enables retention (and for infants, grants per-infant `video_retention` parental consent).
3. **Private Storage & Deletion**: Opt-in videos are stored outside any public static folder and served only via authenticated ownership/share-verified endpoints. Users can delete retained videos individually or purge all via Privacy & Settings.
4. **Explicit Sharing & Consent**:
   - Sports sessions are private until shared with `explicit_permission=True`.
   - Infant camera recording requires active `camera_recording` parental consent; clinician access requires an active `InfantSessionShare`, with `include_videos` controlled separately.
5. **Authentication & Audit**: Passwords are hashed with bcrypt (cost 12); JWTs carry `token_version` so logout and password changes immediately invalidate prior tokens. Security events are recorded in `audit_logs`.
