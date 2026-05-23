"""
Flask API for personalized coaching system.
Bridges Firebase Auth users to the SQLite-backed coaching engine.

Usage:
    pip install flask flask-cors
    python scripts/coach_api.py
    
Then access:
    http://localhost:5000/api/docs
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from user_manager import UserManager
from analytics import AnalyticsTracker
from personalized_coach import PersonalizedCoach


app = Flask(__name__)
CORS(app)

# Initialize managers
user_manager = UserManager()
analytics_tracker = AnalyticsTracker()
coach = PersonalizedCoach(user_manager, analytics_tracker)

# Model checkpoint path
MODEL_CKPT = PROJECT_ROOT / "runs" / "exp_bat" / "best.pt"
POSE_MODEL_PATH = "yolov8n-pose.pt"


# ============================================================================
# HELPER: resolve user from firebase_uid
# ============================================================================

def _get_user_by_firebase_uid(firebase_uid: str):
    """Look up user by firebase_uid, return (user_dict, None) or (None, error_response)."""
    if not firebase_uid:
        return None, (jsonify({"success": False, "error": "firebase_uid is required"}), 400)
    user = user_manager.get_user_by_firebase_uid(firebase_uid)
    if not user:
        return None, (jsonify({"success": False, "error": "User not found. Call /api/users/sync first."}), 404)
    return user, None


# ============================================================================
# USER MANAGEMENT ENDPOINTS (original)
# ============================================================================

@app.route("/api/users", methods=["GET"])
def list_users():
    """Get all users."""
    try:
        users = user_manager.list_users()
        return jsonify({"success": True, "users": users})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users", methods=["POST"])
def create_user():
    """Create new user."""
    try:
        data = request.json
        user_id = user_manager.create_user(
            username=data["username"],
            email=data.get("email"),
            full_name=data.get("full_name"),
            skill_level=data.get("skill_level", "beginner"),
        )
        return jsonify({
            "success": True,
            "user_id": user_id,
            "message": f"User {data['username']} created"
        })
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>", methods=["GET"])
def get_user(username: str):
    """Get user profile."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        prefs = user_manager.get_user_preferences(user["user_id"])
        return jsonify({
            "success": True,
            "user": user,
            "preferences": prefs
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>", methods=["DELETE"])
def delete_user(username: str):
    """Delete user."""
    try:
        if user_manager.delete_user(username):
            return jsonify({"success": True, "message": f"User {username} deleted"})
        else:
            return jsonify({"success": False, "error": "User not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>/preferences", methods=["POST"])
def set_preferences(username: str):
    """Set user preferences."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        data = request.json
        user_manager.set_user_preferences(
            user_id=user["user_id"],
            feedback_style=data.get("feedback_style"),
            focus_shots=data.get("focus_shots"),
            practice_frequency=data.get("practice_frequency"),
        )
        
        return jsonify({"success": True, "message": "Preferences updated"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# PREDICTION ENDPOINTS (original)
# ============================================================================

@app.route("/api/predict", methods=["POST"])
def record_prediction():
    """Record a prediction."""
    try:
        user = user_manager.get_user(request.json["username"])
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        data = request.json
        pred_id = analytics_tracker.record_prediction(
            user_id=user["user_id"],
            video_path=data.get("video_path", ""),
            predicted_shot=data["predicted_shot"],
            confidence=data["confidence"],
            top_k_predictions=data.get("top_k_predictions"),
        )
        
        return jsonify({
            "success": True,
            "prediction_id": pred_id,
            "message": "Prediction recorded"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/feedback", methods=["POST"])
def record_feedback():
    """Record feedback on a prediction."""
    try:
        data = request.json
        feedback_id = analytics_tracker.record_feedback(
            prediction_id=data["prediction_id"],
            actual_shot=data.get("actual_shot"),
            is_correct=data.get("is_correct"),
            user_feedback=data.get("user_feedback"),
        )
        
        return jsonify({
            "success": True,
            "feedback_id": feedback_id,
            "message": "Feedback recorded"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# ANALYTICS ENDPOINTS (original)
# ============================================================================

@app.route("/api/users/<username>/stats", methods=["GET"])
def get_user_stats(username: str):
    """Get user statistics."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        days = request.args.get("days", type=int)
        stats = analytics_tracker.get_user_stats(user["user_id"], days=days)
        
        return jsonify({"success": True, "stats": stats})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>/trajectory", methods=["GET"])
def get_trajectory(username: str):
    """Get improvement trajectory."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        days = request.args.get("days", 30, type=int)
        shot_type = request.args.get("shot_type")
        
        trajectory = analytics_tracker.get_improvement_trajectory(
            user["user_id"],
            shot_type=shot_type,
            days=days
        )
        
        return jsonify({"success": True, "trajectory": trajectory})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>/recent-predictions", methods=["GET"])
def get_recent_predictions(username: str):
    """Get recent predictions."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        limit = request.args.get("limit", 10, type=int)
        predictions = analytics_tracker.get_recent_predictions(user["user_id"], limit=limit)
        
        return jsonify({"success": True, "predictions": predictions})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>/weak-shots", methods=["GET"])
def get_weak_shots(username: str):
    """Get weak shots for user."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        threshold = request.args.get("threshold", 0.6, type=float)
        weak_shots = analytics_tracker.get_weak_shots(user["user_id"], threshold=threshold)
        
        return jsonify({"success": True, "weak_shots": weak_shots})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# COACHING ENDPOINTS (original)
# ============================================================================

@app.route("/api/users/<username>/coaching/session", methods=["GET"])
def get_session_feedback(username: str):
    """Get session coaching feedback."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        recent = request.args.get("recent", 5, type=int)
        feedback = coach.get_session_feedback(user["user_id"], recent_predictions=recent)
        
        return jsonify({"success": True, "feedback": feedback})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/users/<username>/coaching/report", methods=["GET"])
def get_coaching_report(username: str):
    """Get comprehensive coaching report."""
    try:
        user = user_manager.get_user(username)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        report = coach.get_overall_coaching_report(user["user_id"])
        
        return jsonify({"success": True, "report": report})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# FIREBASE USER SYNC ENDPOINT (NEW)
# ============================================================================

@app.route("/api/users/sync", methods=["POST"])
def sync_user():
    """Sync a Firebase Auth user with the local SQLite DB.

    Accepts: { firebase_uid, email, display_name }
    Returns the user profile and preferences.
    """
    try:
        data = request.json
        firebase_uid = data.get("firebase_uid")
        if not firebase_uid:
            return jsonify({"success": False, "error": "firebase_uid is required"}), 400

        user = user_manager.get_or_create_by_firebase_uid(
            firebase_uid=firebase_uid,
            email=data.get("email"),
            display_name=data.get("display_name"),
        )

        prefs = user_manager.get_user_preferences(user["user_id"])

        return jsonify({
            "success": True,
            "user": user,
            "preferences": prefs,
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# /api/me/* ENDPOINTS — keyed by firebase_uid (NEW)
# ============================================================================

@app.route("/api/me/stats", methods=["GET"])
def me_stats():
    """Get stats for the current Firebase user."""
    try:
        user, err = _get_user_by_firebase_uid(request.args.get("firebase_uid"))
        if err:
            return err
        days = request.args.get("days", type=int)
        stats = analytics_tracker.get_user_stats(user["user_id"], days=days)
        return jsonify({"success": True, "stats": stats})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/me/coaching/session", methods=["GET"])
def me_session_feedback():
    """Get session feedback for the current Firebase user."""
    try:
        user, err = _get_user_by_firebase_uid(request.args.get("firebase_uid"))
        if err:
            return err
        recent = request.args.get("recent", 5, type=int)
        feedback = coach.get_session_feedback(user["user_id"], recent_predictions=recent)
        return jsonify({"success": True, "feedback": feedback})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/me/coaching/report", methods=["GET"])
def me_coaching_report():
    """Get coaching report for the current Firebase user."""
    try:
        user, err = _get_user_by_firebase_uid(request.args.get("firebase_uid"))
        if err:
            return err
        report = coach.get_overall_coaching_report(user["user_id"])
        return jsonify({"success": True, "report": report})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/me/recent-predictions", methods=["GET"])
def me_recent_predictions():
    """Get recent predictions for the current Firebase user."""
    try:
        user, err = _get_user_by_firebase_uid(request.args.get("firebase_uid"))
        if err:
            return err
        limit = request.args.get("limit", 10, type=int)
        predictions = analytics_tracker.get_recent_predictions(user["user_id"], limit=limit)
        return jsonify({"success": True, "predictions": predictions})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/me/preferences", methods=["POST"])
def me_preferences():
    """Set preferences for the current Firebase user."""
    try:
        data = request.json
        user, err = _get_user_by_firebase_uid(data.get("firebase_uid"))
        if err:
            return err
        user_manager.set_user_preferences(
            user_id=user["user_id"],
            feedback_style=data.get("feedback_style"),
            focus_shots=data.get("focus_shots"),
            practice_frequency=data.get("practice_frequency"),
        )
        return jsonify({"success": True, "message": "Preferences updated"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# VIDEO UPLOAD + ML INFERENCE ENDPOINT (NEW)
# ============================================================================

@app.route("/api/predict/video", methods=["POST"])
def predict_video():
    """Upload a video, run ML inference, and return personalized results.

    Accepts multipart form:
      - video: the video file
      - firebase_uid: Firebase UID string
    
    Returns predicted shot, confidence, top-k, coaching tips, and session feedback.
    """
    tmpdir = None
    try:
        firebase_uid = request.form.get("firebase_uid")
        user, err = _get_user_by_firebase_uid(firebase_uid)
        if err:
            return err

        if "video" not in request.files:
            return jsonify({"success": False, "error": "No video file uploaded"}), 400

        video_file = request.files["video"]
        if video_file.filename == "":
            return jsonify({"success": False, "error": "Empty filename"}), 400

        # Save uploaded video to temp dir
        tmpdir = Path(tempfile.mkdtemp(prefix="coach_predict_"))
        ext = Path(video_file.filename).suffix or ".mp4"
        video_path = tmpdir / f"upload{ext}"
        video_file.save(str(video_path))

        # --- ML Inference ---
        try:
            import torch
            import numpy as np
            from model import PoseTransformer
            from extract_poses import extract_clip
            from ultralytics import YOLO
        except ImportError as ie:
            return jsonify({
                "success": False,
                "error": f"ML dependencies not available: {ie}. "
                         "Install torch, ultralytics, etc. for video analysis."
            }), 503

        if not MODEL_CKPT.exists():
            return jsonify({
                "success": False,
                "error": f"Model checkpoint not found at {MODEL_CKPT}. "
                         "Train the model first or place best.pt in runs/exp_bat/."
            }), 503

        device = "cuda" if torch.cuda.is_available() else "cpu"

        # Load trained classifier
        ckpt = torch.load(str(MODEL_CKPT), map_location=device, weights_only=False)
        class_index = ckpt["class_index"]
        id_to_name = {v: k for k, v in class_index.items()}
        num_classes = len(class_index)

        model = PoseTransformer(num_classes=num_classes).to(device)
        model.load_state_dict(ckpt["state_dict"])
        model.eval()

        # Extract pose keypoints
        pose_model = YOLO(POSE_MODEL_PATH)
        seq = extract_clip(video_path, pose_model)
        if seq is None:
            return jsonify({
                "success": False,
                "error": "Pose extraction failed — couldn't detect a batsman reliably. "
                         "Use a clearer video (2-4s, behind-the-bowler angle)."
            }), 422

        # Run inference
        x = torch.from_numpy(seq.reshape(seq.shape[0], -1)).unsqueeze(0).to(device)
        with torch.no_grad():
            logits = model(x)
            probs = torch.softmax(logits, dim=-1)[0]

        topk = min(5, num_classes)
        top_k_values, top_k_indices = torch.topk(probs, topk)
        top_k_values = top_k_values.cpu().numpy()
        top_k_indices = top_k_indices.cpu().numpy()

        predicted_shot = id_to_name[int(top_k_indices[0])]
        confidence = float(top_k_values[0])
        top_k_dict = {
            id_to_name[int(idx)]: float(prob)
            for prob, idx in zip(top_k_values, top_k_indices)
        }

        # Record prediction in analytics DB
        prediction_id = analytics_tracker.record_prediction(
            user_id=user["user_id"],
            video_path=video_file.filename,
            predicted_shot=predicted_shot,
            confidence=confidence,
            top_k_predictions=top_k_dict,
        )

        # Get coaching tips for the predicted shot
        coaching_tips = {}
        if predicted_shot in coach.SHOT_TIPS:
            coaching_tips[predicted_shot] = coach.SHOT_TIPS[predicted_shot]

        # Get session feedback
        session_feedback = coach.get_session_feedback(
            user["user_id"], recent_predictions=5
        )

        return jsonify({
            "success": True,
            "predicted_shot": predicted_shot,
            "confidence": confidence,
            "top_k": top_k_dict,
            "prediction_id": prediction_id,
            "coaching_tips": coaching_tips,
            "session_feedback": session_feedback,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if tmpdir and tmpdir.exists():
            shutil.rmtree(tmpdir, ignore_errors=True)


# ============================================================================
# HEALTH & DOCS
# ============================================================================

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "version": "2.0",
        "model_available": MODEL_CKPT.exists(),
        "model_path": str(MODEL_CKPT),
    })


@app.route("/api/docs", methods=["GET"])
def api_docs():
    """API documentation."""
    docs = {
        "api_version": "2.0",
        "endpoints": {
            "firebase_sync": {
                "POST /api/users/sync": "Sync Firebase user (body: {firebase_uid, email, display_name})",
            },
            "me_endpoints (firebase_uid)": {
                "GET /api/me/stats?firebase_uid=X": "Get user statistics",
                "GET /api/me/coaching/session?firebase_uid=X": "Get session feedback",
                "GET /api/me/coaching/report?firebase_uid=X": "Get coaching report",
                "GET /api/me/recent-predictions?firebase_uid=X": "Get recent predictions",
                "POST /api/me/preferences": "Set preferences (body includes firebase_uid)",
            },
            "video_inference": {
                "POST /api/predict/video": "Upload video for ML shot prediction (multipart: video, firebase_uid)",
            },
            "users (legacy/username)": {
                "GET /api/users": "List all users",
                "POST /api/users": "Create new user",
                "GET /api/users/<username>": "Get user profile",
                "DELETE /api/users/<username>": "Delete user",
                "POST /api/users/<username>/preferences": "Set preferences",
            },
            "predictions (legacy)": {
                "POST /api/predict": "Record prediction",
                "POST /api/feedback": "Record feedback",
                "GET /api/users/<username>/recent-predictions": "Get recent predictions",
            },
            "analytics (legacy)": {
                "GET /api/users/<username>/stats": "Get user statistics",
                "GET /api/users/<username>/trajectory": "Get improvement trajectory",
                "GET /api/users/<username>/weak-shots": "Get weak shots",
            },
            "coaching (legacy)": {
                "GET /api/users/<username>/coaching/session": "Get session feedback",
                "GET /api/users/<username>/coaching/report": "Get coaching report",
            },
        },
    }
    return jsonify(docs)


if __name__ == "__main__":
    print("\n" + "="*70)
    print("Cricket Coach API — Personalized Coaching System v2.0")
    print("="*70)
    print(f"\n  Model checkpoint: {MODEL_CKPT}")
    print(f"  Model available:  {MODEL_CKPT.exists()}")
    print(f"\n  API Documentation: http://localhost:5000/api/docs")
    print(f"  Health Check:      http://localhost:5000/api/health")
    print("\n" + "="*70 + "\n")
    
    app.run(debug=True, host="0.0.0.0", port=5000)
