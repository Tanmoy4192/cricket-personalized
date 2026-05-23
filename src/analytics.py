"""User performance analytics and statistics."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "user_data.db"


class AnalyticsTracker:
    """Tracks user predictions, performance metrics, and generates statistics."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path)
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema for predictions."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    video_path TEXT NOT NULL,
                    predicted_shot TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    top_k_predictions TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prediction_id INTEGER NOT NULL,
                    actual_shot TEXT,
                    is_correct BOOLEAN,
                    user_feedback TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (prediction_id) REFERENCES predictions(prediction_id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    shot_type TEXT NOT NULL,
                    total_attempts INTEGER DEFAULT 0,
                    correct_predictions INTEGER DEFAULT 0,
                    avg_confidence REAL DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, shot_type),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)
            conn.commit()

    def record_prediction(
        self,
        user_id: int,
        video_path: str,
        predicted_shot: str,
        confidence: float,
        top_k_predictions: Optional[dict] = None,
    ) -> int:
        """Record a prediction. Returns prediction_id."""
        import json
        
        top_k_json = json.dumps(top_k_predictions) if top_k_predictions else None
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO predictions 
                (user_id, video_path, predicted_shot, confidence, top_k_predictions)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, video_path, predicted_shot, confidence, top_k_json),
            )
            prediction_id = cursor.lastrowid
            conn.commit()
            return prediction_id

    def record_feedback(
        self,
        prediction_id: int,
        actual_shot: Optional[str] = None,
        is_correct: Optional[bool] = None,
        user_feedback: Optional[str] = None,
    ) -> int:
        """Record user feedback on a prediction. Returns feedback_id."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO feedback 
                (prediction_id, actual_shot, is_correct, user_feedback)
                VALUES (?, ?, ?, ?)
                """,
                (prediction_id, actual_shot, is_correct, user_feedback),
            )
            feedback_id = cursor.lastrowid
            conn.commit()
            
            # Update performance metrics if feedback provided
            if is_correct is not None or actual_shot is not None:
                self._update_metrics(prediction_id)
            
            return feedback_id

    def _update_metrics(self, prediction_id: int) -> None:
        """Update performance metrics based on feedback."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Get prediction and feedback
            pred = conn.execute(
                "SELECT user_id, predicted_shot, confidence FROM predictions WHERE prediction_id = ?",
                (prediction_id,),
            ).fetchone()
            
            fb = conn.execute(
                "SELECT actual_shot, is_correct FROM feedback WHERE prediction_id = ?",
                (prediction_id,),
            ).fetchone()
            
            if not pred or not fb:
                return
            
            user_id = pred["user_id"]
            shot_type = fb["actual_shot"] or pred["predicted_shot"]
            is_correct = fb["is_correct"]
            confidence = pred["confidence"]
            
            # Upsert metrics
            conn.execute(
                """
                INSERT INTO performance_metrics 
                (user_id, shot_type, total_attempts, correct_predictions, avg_confidence, last_updated)
                VALUES (?, ?, 1, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, shot_type) DO UPDATE SET
                    total_attempts = total_attempts + 1,
                    correct_predictions = correct_predictions + ?,
                    avg_confidence = (avg_confidence * (total_attempts - 1) + ?) / total_attempts,
                    last_updated = CURRENT_TIMESTAMP
                """,
                (user_id, shot_type, 1 if is_correct else 0, confidence, 1 if is_correct else 0, confidence),
            )
            conn.commit()

    def get_user_stats(self, user_id: int, days: Optional[int] = None) -> dict:
        """Get user performance statistics. If days is set, filter by last N days."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Overall stats
            query = "SELECT COUNT(*) as total_predictions FROM predictions WHERE user_id = ?"
            params = [user_id]
            
            if days:
                cutoff = datetime.now() - timedelta(days=days)
                query += " AND created_at > ?"
                params.append(cutoff.isoformat())
            
            total = conn.execute(query, params).fetchone()["total_predictions"]
            
            # Get metrics per shot type
            metrics_query = "SELECT * FROM performance_metrics WHERE user_id = ? ORDER BY correct_predictions DESC"
            metrics = conn.execute(metrics_query, [user_id]).fetchall()
            
            shot_stats = {}
            for m in metrics:
                shot_stats[m["shot_type"]] = {
                    "total_attempts": m["total_attempts"],
                    "correct_predictions": m["correct_predictions"],
                    "accuracy": (m["correct_predictions"] / m["total_attempts"] * 100) if m["total_attempts"] > 0 else 0,
                    "avg_confidence": round(m["avg_confidence"], 3),
                }
            
            return {
                "total_predictions": total,
                "shot_statistics": shot_stats,
                "strongest_shots": sorted(
                    shot_stats.items(),
                    key=lambda x: x[1]["accuracy"],
                    reverse=True
                )[:3],
                "weakest_shots": sorted(
                    shot_stats.items(),
                    key=lambda x: x[1]["accuracy"]
                )[:3],
            }

    def get_weak_shots(self, user_id: int, threshold: float = 0.6) -> list[str]:
        """Get shots where user accuracy is below threshold."""
        stats = self.get_user_stats(user_id)
        weak_shots = [
            shot_type
            for shot_type, data in stats.get("shot_statistics", {}).items()
            if data["accuracy"] < threshold * 100 and data["total_attempts"] >= 3
        ]
        return weak_shots

    def get_improvement_trajectory(self, user_id: int, shot_type: Optional[str] = None, days: int = 30) -> dict:
        """Track improvement over time (last N days)."""
        cutoff = datetime.now() - timedelta(days=days)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            query = """
                SELECT 
                    DATE(p.created_at) as date,
                    COUNT(*) as attempts,
                    SUM(CASE WHEN f.is_correct THEN 1 ELSE 0 END) as correct_count,
                    AVG(p.confidence) as avg_conf
                FROM predictions p
                LEFT JOIN feedback f ON p.prediction_id = f.prediction_id
                WHERE p.user_id = ? AND p.created_at > ?
            """
            params = [user_id, cutoff.isoformat()]
            
            if shot_type:
                query += " AND p.predicted_shot = ?"
                params.append(shot_type)
            
            query += " GROUP BY DATE(p.created_at) ORDER BY date"
            
            rows = conn.execute(query, params).fetchall()
            
            trajectory = []
            for row in rows:
                accuracy = (row["correct_count"] / row["attempts"] * 100) if row["attempts"] else 0
                trajectory.append({
                    "date": row["date"],
                    "attempts": row["attempts"],
                    "accuracy": round(accuracy, 1),
                    "avg_confidence": round(row["avg_conf"], 3) if row["avg_conf"] else 0,
                })
            
            return {
                "shot_type": shot_type or "all",
                "period_days": days,
                "trajectory": trajectory,
            }

    def get_recent_predictions(self, user_id: int, limit: int = 10) -> list[dict]:
        """Get recent predictions for a user."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            rows = conn.execute(
                """
                SELECT p.*, f.actual_shot, f.is_correct
                FROM predictions p
                LEFT JOIN feedback f ON p.prediction_id = f.prediction_id
                WHERE p.user_id = ?
                ORDER BY p.created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            
            return [dict(row) for row in rows]


if __name__ == "__main__":
    tracker = AnalyticsTracker()
    
    # Example usage
    pred_id = tracker.record_prediction(
        user_id=1,
        video_path="/path/to/video.mp4",
        predicted_shot="Cover Drive",
        confidence=0.95,
        top_k_predictions={"Cover Drive": 0.95, "Straight Drive": 0.04}
    )
    
    tracker.record_feedback(pred_id, actual_shot="Cover Drive", is_correct=True)
    
    stats = tracker.get_user_stats(1)
    print(f"User stats: {stats}")
