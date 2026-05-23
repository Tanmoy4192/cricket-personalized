"""Personalized coaching engine that generates feedback based on user data."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from analytics import AnalyticsTracker
from user_manager import UserManager

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class PersonalizedCoach:
    """Generates personalized feedback and coaching recommendations."""

    # Shot classifications for personalized tips
    SHOT_CATEGORIES = {
        "Aggressive": ["Lofted Legside", "Lofted Offside", "Upper Cut", "Hook"],
        "Ground Play": ["Cover Drive", "Straight Drive", "Pull", "Square Cut"],
        "Defensive": ["Defensive", "Late Cut"],
        "Sweeps": ["Sweep", "Reverse Sweep", "Scoop"],
        "Down the Line": ["Down The Wicket"],
    }

    # Coaching tips per shot type
    SHOT_TIPS = {
        "Cover Drive": "Keep your head steady, drive through the line, and complete your follow-through.",
        "Straight Drive": "Move to the pitch, use your body weight, and drive straight down the ground.",
        "Pull": "Get closer to the ball, rotate your shoulders, and time it early.",
        "Hook": "Watch the ball carefully, play it late, and keep your head behind the line.",
        "Square Cut": "Shift your weight, get close to the ball, and cut with a horizontal bat.",
        "Sweep": "Get low, position yourself, and sweep from outside off-stump.",
        "Reverse Sweep": "Reverse your grip subtly, watch the ball, and execute under control.",
        "Lofted Legside": "Use your bottom hand, generate bat speed, and lift early.",
        "Lofted Offside": "Plant your front foot, create room, and lift over covers.",
        "Defensive": "Let the ball come to you, keep the bat straight, and defend solidly.",
        "Late Cut": "Get your hands high, open the face, and place it down.",
        "Upper Cut": "Make room, elevate the bat at impact, and clear the field.",
        "Down The Wicket": "Attack the bowler, use footwork, and drive through the line.",
        "Scoop": "Wait for the right delivery, flick the bat up, and play the shot decisively.",
        "Flick": "Pick the line early, use wrists, and flick to mid-wicket area.",
    }

    def __init__(
        self,
        user_manager: Optional[UserManager] = None,
        analytics_tracker: Optional[AnalyticsTracker] = None,
    ):
        self.user_manager = user_manager or UserManager()
        self.analytics = analytics_tracker or AnalyticsTracker()

    def get_session_feedback(self, user_id: int, recent_predictions: int = 5) -> dict:
        """Generate feedback for the current session (last N predictions)."""
        predictions = self.analytics.get_recent_predictions(user_id, limit=recent_predictions)
        stats = self.analytics.get_user_stats(user_id)
        user = self.user_manager.get_user_by_id(user_id)

        if not predictions:
            return {
                "user_name": user.get("full_name", "Coach") if user else "Coach",
                "session_summary": "No predictions recorded yet. Start practicing to get feedback!",
                "recommendations": ["Record your first shot to begin coaching"],
            }

        correct = sum(1 for p in predictions if p.get("is_correct"))
        session_accuracy = (correct / len(predictions) * 100) if predictions else 0

        feedback = {
            "user_name": user.get("full_name", "Player") if user else "Player",
            "session_accuracy": round(session_accuracy, 1),
            "shots_analyzed": len(predictions),
            "predictions": [
                {
                    "shot": p["predicted_shot"],
                    "confidence": round(p["confidence"], 3),
                    "correct": p.get("is_correct"),
                }
                for p in predictions
            ],
            "session_summary": self._generate_session_summary(predictions, session_accuracy),
            "recommendations": self._generate_recommendations(user_id, stats),
            "technical_tips": self._get_relevant_tips(predictions),
        }

        return feedback

    def get_overall_coaching_report(self, user_id: int) -> dict:
        """Generate comprehensive coaching report based on all user data."""
        stats = self.analytics.get_user_stats(user_id)
        trajectory = self.analytics.get_improvement_trajectory(user_id)
        weak_shots = self.analytics.get_weak_shots(user_id, threshold=0.65)
        user = self.user_manager.get_user_by_id(user_id)
        prefs = self.user_manager.get_user_preferences(user_id)

        shot_stats = stats.get("shot_statistics", {})
        overall_accuracy = (
            sum(s["correct_predictions"] for s in shot_stats.values())
            / sum(s["total_attempts"] for s in shot_stats.values())
            * 100
            if shot_stats
            else 0
        )

        report = {
            "player": user.get("full_name", "Player") if user else "Player",
            "skill_level": user.get("skill_level", "beginner") if user else "beginner",
            "overall_statistics": {
                "total_predictions": stats["total_predictions"],
                "overall_accuracy": round(overall_accuracy, 1),
                "shot_breakdown": shot_stats,
            },
            "strong_areas": [shot for shot, _ in stats.get("strongest_shots", [])],
            "improvement_areas": [shot for shot, _ in stats.get("weakest_shots", [])],
            "weak_shots_requiring_practice": weak_shots,
            "improvement_trajectory": trajectory,
            "personalized_plan": self._create_training_plan(user_id, weak_shots, prefs),
            "motivational_insights": self._generate_motivational_message(user_id, overall_accuracy, trajectory),
        }

        return report

    def _generate_session_summary(self, predictions: list, accuracy: float) -> str:
        """Generate a summary of the current session."""
        if accuracy >= 90:
            return "Excellent session! Your shot recognition is outstanding."
        elif accuracy >= 75:
            return "Great session! You're executing shots with good consistency."
        elif accuracy >= 60:
            return "Good effort! Focus on technique refinement in your weak areas."
        else:
            return "Keep practicing! Consistency will improve with focused training."

    def _generate_recommendations(self, user_id: int, stats: dict) -> list[str]:
        """Generate personalized recommendations."""
        recommendations = []
        weak_shots = self.analytics.get_weak_shots(user_id, threshold=0.70)

        if weak_shots:
            weak_str = ", ".join(weak_shots[:2])
            recommendations.append(f"Focus on improving: {weak_str}")

        strongest = stats.get("strongest_shots", [])
        if strongest:
            shot = strongest[0][0]
            recommendations.append(f"Build on your strength in {shot}. Practice similar shots.")

        # Check shot categories
        shot_stats = stats.get("shot_statistics", {})
        if shot_stats:
            for category, shots in self.SHOT_CATEGORIES.items():
                cat_accuracies = [
                    shot_stats[s]["accuracy"]
                    for s in shots
                    if s in shot_stats
                ]
                if cat_accuracies and sum(cat_accuracies) / len(cat_accuracies) < 60:
                    recommendations.append(f"Work on {category.lower()} shots. They need refinement.")

        if not recommendations:
            recommendations.append("Continue consistent practice to build muscle memory.")

        return recommendations[:3]  # Top 3 recommendations

    def _get_relevant_tips(self, predictions: list) -> dict:
        """Get technical tips for shots executed in this session."""
        tips = {}
        for p in predictions:
            shot = p["predicted_shot"]
            if shot in self.SHOT_TIPS and shot not in tips:
                tips[shot] = self.SHOT_TIPS[shot]
        return tips

    def _create_training_plan(
        self,
        user_id: int,
        weak_shots: list[str],
        prefs: Optional[dict] = None,
    ) -> dict:
        """Create a personalized training plan."""
        prefs = prefs or {}
        focus_shots = prefs.get("focus_shots", [])
        frequency = prefs.get("practice_frequency", "3-4 times per week")

        plan = {
            "frequency": frequency,
            "focus_areas": weak_shots[:3],  # Top 3 weak shots
            "daily_practice_routine": [
                {"phase": "Warm-up", "duration": "5 min", "focus": "All shots (low intensity)"},
                {"phase": "Main Training", "duration": "20 min", "focus": ", ".join(weak_shots[:2]) if weak_shots else "General shots"},
                {"phase": "Targeted Work", "duration": "10 min", "focus": weak_shots[0] if weak_shots else "Consistency"},
                {"phase": "Cool-down", "duration": "5 min", "focus": "Defense and footwork"},
            ],
            "weekly_goals": [
                f"Improve {weak_shots[0]} accuracy by 10%" if weak_shots else "Achieve 75% overall accuracy",
                "Record 30+ shots",
                "Focus on footwork and head position",
            ],
        }

        return plan

    def _generate_motivational_message(
        self,
        user_id: int,
        overall_accuracy: float,
        trajectory: dict,
    ) -> str:
        """Generate motivational message based on progress."""
        messages = []

        if overall_accuracy >= 80:
            messages.append("You're playing like a pro! Keep up the excellent work.")
        elif overall_accuracy >= 60:
            messages.append("Solid progress! You're building great foundations.")
        else:
            messages.append("Every great cricketer started here. Keep practicing!")

        # Check trajectory
        traj = trajectory.get("trajectory", [])
        if len(traj) >= 2:
            recent_acc = traj[-1]["accuracy"]
            older_acc = traj[0]["accuracy"]
            if recent_acc > older_acc:
                improvement = recent_acc - older_acc
                messages.append(f"Great improvement! Your accuracy has increased by {improvement:.1f}% over the period.")
            elif recent_acc == older_acc:
                messages.append("Maintain your focus to push accuracy higher.")

        return " ".join(messages)


def print_coaching_report(report: dict) -> None:
    """Pretty print a coaching report."""
    print("\n" + "=" * 70)
    print(f"PERSONALIZED COACHING REPORT: {report['player']}")
    print("=" * 70)

    print(f"\nSkill Level: {report['skill_level'].upper()}")
    print(f"Overall Accuracy: {report['overall_statistics']['overall_accuracy']}%")
    print(f"Total Predictions: {report['overall_statistics']['total_predictions']}")

    print("\n📊 SHOT BREAKDOWN:")
    for shot, stats in report["overall_statistics"]["shot_breakdown"].items():
        acc = stats["accuracy"]
        print(
            f"  {shot}: {acc:.1f}% ({stats['correct_predictions']}/{stats['total_attempts']} correct)"
        )

    print(f"\n✅ STRONG AREAS: {', '.join(report['strong_areas']) or 'None yet'}")
    print(f"⚠️  WEAK AREAS: {', '.join(report['improvement_areas']) or 'None'}")

    if report["weak_shots_requiring_practice"]:
        print(
            f"\n🎯 PRIORITY PRACTICE AREAS:\n  • "
            + "\n  • ".join(report["weak_shots_requiring_practice"])
        )

    print("\n📈 TRAINING PLAN:")
    plan = report["personalized_plan"]
    print(f"  Frequency: {plan['frequency']}")
    print(f"  Focus Areas: {', '.join(plan['focus_areas'])}")
    print("  Daily Routine:")
    for phase in plan["daily_practice_routine"]:
        print(f"    - {phase['phase']}: {phase['duration']} ({phase['focus']})")

    print(f"\n💪 MOTIVATION:\n  {report['motivational_insights']}")
    print("\n" + "=" * 70 + "\n")


if __name__ == "__main__":
    coach = PersonalizedCoach()
    
    # Test with user 1 (assuming they exist from analytics test)
    print("Session Feedback:")
    print(coach.get_session_feedback(1))
    
    print("\nOverall Report:")
    report = coach.get_overall_coaching_report(1)
    print_coaching_report(report)
