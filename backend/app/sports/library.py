"""Exercise library definitions for Squat, Lunge, and Push-up."""
from typing import Dict, Any, List


EXERCISES: Dict[str, Dict[str, Any]] = {
    "squat": {
        "slug": "squat",
        "name": "Bodyweight Squat",
        "category": "Lower Body Compound",
        "description": (
            "Evaluates bilateral lower-limb coordination, knee tracking, trunk inclination, "
            "and hip-knee flexion symmetry during controlled squat repetitions."
        ),
        "step_by_step_instructions": [
            "Stand with feet roughly shoulder-width apart and toes angled slightly outward.",
            "Keep your gaze forward and brace your trunk gently before descending.",
            "Initiate by sending hips back and bending knees smoothly in the same rhythm.",
            "Descend to a comfortable, controlled depth without rounding your lower back.",
            "Press evenly through both feet to return to full standing posture.",
        ],
        "camera_positioning_guidance": (
            "Place the camera at hip height, 2.0 to 3.0 meters away, so your full body from head "
            "to ankles remains inside the frame throughout the entire movement. Use even front lighting."
        ),
        "supported_camera_views": ["front", "side"],
        "recommended_view": "front",
        "relevant_landmarks": [
            "left_shoulder (11)", "right_shoulder (12)",
            "left_hip (23)", "right_hip (24)",
            "left_knee (25)", "right_knee (26)",
            "left_ankle (27)", "right_ankle (28)",
        ],
        "analysis_configuration": {
            "min_frames": 10,
            "min_valid_pose_ratio": 0.55,
            "min_landmark_visibility": 0.55,
            "rep_peak_threshold_deg": 25.0,
            "measurable_dimensions": [
                "Knee alignment (medial/lateral tracking in front view)",
                "Trunk inclination relative to vertical (side/front projection)",
                "Hip and knee coordination timing",
                "Left-right knee flexion symmetry",
                "Cycle-to-cycle movement consistency",
            ],
        },
        "general_correction_guidance": [
            "Keep knees tracking roughly in line with the middle of your feet rather than collapsing inward.",
            "Maintain an even weight distribution across heel, big toe, and little toe.",
            "Control the lowering phase (2–3 seconds) to improve consistency across repetitions.",
            "Stop and consult a qualified physiotherapist if any movement causes pain or discomfort.",
        ],
    },
    "lunge": {
        "slug": "lunge",
        "name": "Split / Forward Lunge",
        "category": "Unilateral Lower Body & Balance",
        "description": (
            "Evaluates unilateral front-knee tracking, upright trunk control, left-right "
            "symmetry across sides, and balance stability during split-stance lunges."
        ),
        "step_by_step_instructions": [
            "Stand tall with feet hip-width apart and hands on hips or naturally at your sides.",
            "Step forward into a comfortable split stance (or start directly in split stance).",
            "Lower straight down until both knees reach approximately 80–95 degrees, keeping the front heel grounded.",
            "Keep your torso upright and pelvis level without leaning sharply to either side.",
            "Drive through the front foot to return cleanly to the starting position, then repeat.",
        ],
        "camera_positioning_guidance": (
            "Position the camera at waist height, 2.5 to 3.5 meters away. Front view best captures "
            "front-knee alignment and lateral balance; side view best captures knee depth and trunk lean."
        ),
        "supported_camera_views": ["front", "side"],
        "recommended_view": "front",
        "relevant_landmarks": [
            "left_shoulder (11)", "right_shoulder (12)",
            "left_hip (23)", "right_hip (24)",
            "left_knee (25)", "right_knee (26)",
            "left_ankle (27)", "right_ankle (28)",
        ],
        "analysis_configuration": {
            "min_frames": 10,
            "min_valid_pose_ratio": 0.55,
            "min_landmark_visibility": 0.55,
            "rep_peak_threshold_deg": 22.0,
            "measurable_dimensions": [
                "Front-knee alignment and tracking",
                "Trunk position and uprightness",
                "Left-right side differences",
                "Movement consistency across repetitions",
                "Lateral pelvic/shoulder balance observations",
            ],
        },
        "general_correction_guidance": [
            "Take a wide enough stance laterally (hip-width tracks, not tightrope) to stabilize balance.",
            "Keep the front knee aligned over the second and third toes during descent.",
            "Avoid letting the torso drop sharply forward over the front thigh.",
            "If balance feels unsteady, perform split squats near a wall or chair for support.",
        ],
    },
    "pushup": {
        "slug": "pushup",
        "name": "Standard / Incline Push-up",
        "category": "Upper Body & Trunk Stability",
        "description": (
            "Evaluates shoulder-hip-ankle line alignment, elbow flexion range, trunk stability "
            "against hip sag or piking, and repetition consistency."
        ),
        "step_by_step_instructions": [
            "Place hands slightly wider than shoulder-width under your shoulders on the floor or a stable bench.",
            "Form a straight line from shoulders through hips to ankles by gently engaging glutes and core.",
            "Lower your chest toward the floor with elbows angled roughly 35–55 degrees from your torso.",
            "Pause briefly near the bottom while keeping hips level with your shoulders and ankles.",
            "Press smoothly back to full arm extension without letting your lower back arch.",
        ],
        "camera_positioning_guidance": (
            "Place the camera in a SIDE view (profile), 2.0 to 3.0 meters away at floor or low-bench height, "
            "so shoulder, elbow, wrist, hip, knee, and ankle landmarks are all clearly visible."
        ),
        "supported_camera_views": ["side", "front"],
        "recommended_view": "side",
        "relevant_landmarks": [
            "left_shoulder (11)", "right_shoulder (12)",
            "left_elbow (13)", "right_elbow (14)",
            "left_wrist (15)", "right_wrist (16)",
            "left_hip (23)", "right_hip (24)",
            "left_ankle (27)", "right_ankle (28)",
        ],
        "analysis_configuration": {
            "min_frames": 10,
            "min_valid_pose_ratio": 0.55,
            "min_landmark_visibility": 0.55,
            "rep_peak_threshold_deg": 25.0,
            "measurable_dimensions": [
                "Shoulder-hip-ankle line alignment",
                "Elbow flexion movement range",
                "Trunk stability (sag/pike variance)",
                "Repetition consistency",
            ],
        },
        "general_correction_guidance": [
            "Keep your head neutral and gaze slightly ahead of your fingertips rather than looking up.",
            "Maintain gentle abdominal and gluteal tension so hips move together with your shoulders.",
            "If alignment breaks mid-set, elevate hands onto a sturdy bench or box to build control.",
            "Stop if you experience wrist, elbow, or shoulder discomfort.",
        ],
    },
}


def list_exercises() -> List[Dict[str, Any]]:
    return list(EXERCISES.values())


def get_exercise(slug: str) -> Dict[str, Any] | None:
    return EXERCISES.get(slug.lower())
