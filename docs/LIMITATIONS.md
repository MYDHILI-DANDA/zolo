# MOVEWISE Known Limitations & Clinical Safety Boundaries

1. **Non-Diagnostic Platform**: MOVEWISE does **not** diagnose sports injuries or cerebral palsy, does **not** claim guaranteed injury prevention, and never generates CP probability percentages or clinical accuracy claims.
2. **Adult-Trained Pose Model for Infants**: Browser pose tracking uses `@mediapipe/tasks-vision` PoseLandmarker, which is trained primarily on older children and adults. Infant proportions, curled postures, clothing, and lighting frequently reduce landmark reliability. When visibility or frame reliability falls below thresholds, MOVEWISE marks the session `inconclusive` rather than fabricating measurements.
3. **Inconclusive Video Warning**: An inconclusive infant video never proves normal development and must never delay an in-person paediatric evaluation.
4. **2D Monocular Projection**: Standard webcams capture 2D projections; front-view squats underestimate sagittal trunk lean, and side-view push-ups cannot reliably measure bilateral symmetry.
5. **AI Assistant Fallback**: When `OPENAI_API_KEY` and `GEMINI_API_KEY` are not configured (`LLM_PROVIDER=none`), the assistant operates in a clearly labelled **Rule-Based Fallback** mode grounded in the user's database records.
6. **External Network Requirement for MediaPipe Model**: Browser pose detection downloads the MediaPipe WASM runtime and `pose_landmarker_lite.task` model from Google/jsDelivr CDNs on camera initialization.
