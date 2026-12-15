# MOVEWISE API Contract

Interactive OpenAPI documentation is automatically served at `/docs` and `/openapi.json` when the backend is running.

## Router Prefixes

- `/auth`: `POST /register`, `POST /login`, `POST /logout`, `GET /me`, `POST /onboarding`, `POST /change-password`, `DELETE /account`
- `/users`: `GET /profile`, `PUT /profile`, `GET /specialists/physios`, `GET /specialists/infant-clinicians`, `GET /admin/list`
- `/sports`: `GET /exercises`, `GET /exercises/{slug}`, `GET /sessions`, `GET /sessions/{id}`, `DELETE /sessions/{id}`, `POST /sessions/{id}/video`, `GET /sessions/{id}/video`, `POST /sessions/{id}/share`, `DELETE /sessions/{id}/share/{physio_id}`, `GET /goals`, `POST /goals`, `PATCH /goals/{id}`
- `/sports/analysis`: `POST /submit`
- `/sports/progress`: `GET /summary`
- `/sports/reviews`: `GET /shared-sessions`, `POST /{session_id}`
- `/infants`: `GET ""`, `POST ""`, `GET /reference-milestones`, `GET /{id}`, `PUT /{id}`, `GET /{id}/consents`, `PUT /{id}/consents`, `GET /{id}/shares`, `POST /{id}/share`, `DELETE /{id}/share/{clinician_id}`
- `/infants/development`: `GET /{infant_id}`, `POST ""`
- `/infants/growth`: `GET /{infant_id}`, `POST ""`
- `/infants/movement`: `GET /{infant_id}`, `POST /submit`, `POST /sessions/{id}/video`, `GET /sessions/{id}/video`, `DELETE /sessions/{id}/video`
- `/infants/screening`: `GET /{infant_id}`, `POST /{infant_id}/run`
- `/infants/clinical`: `GET /{infant_id}`, `POST ""`
- `/infants/referrals`: `GET /{infant_id}`, `POST ""`, `PATCH /{referral_id}`
- `/infants/followups`: `GET /{infant_id}`, `POST ""`, `PATCH /{followup_id}`
- `/assistant`: `GET /history`, `GET /suggestions`, `POST /chat`, `DELETE /history`
- `/notifications`: `GET ""`, `POST /{id}/read`, `POST /read-all`
- `/privacy`: `GET /settings`, `PUT /settings`, `DELETE /videos`, `GET /audit-logs`
- `/demo`: `GET /accounts`, `POST /reset`
- `/health`: `GET /health`
