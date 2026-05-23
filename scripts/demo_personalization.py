"""
Demo script showing how to use the personalized coaching system.
Run this to see the full workflow in action.

Usage:
    python scripts/demo_personalization.py
"""

import sys
from pathlib import Path

# Add src to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from user_manager import UserManager
from analytics import AnalyticsTracker
from personalized_coach import PersonalizedCoach, print_coaching_report


def demo_user_creation():
    """Demo 1: Create and manage users"""
    print("\n" + "="*70)
    print("DEMO 1: USER CREATION AND MANAGEMENT")
    print("="*70)
    
    manager = UserManager()
    
    # Create some demo users
    players = [
        ("virat_kohli", "Virat Kohli", "expert"),
        ("ms_dhoni", "MS Dhoni", "advanced"),
        ("rohit_sharma", "Rohit Sharma", "advanced"),
    ]
    
    for username, full_name, skill_level in players:
        try:
            user_id = manager.create_user(
                username=username,
                full_name=full_name,
                skill_level=skill_level,
                email=f"{username}@cricket.com"
            )
            print(f"✅ Created user: {full_name} (ID: {user_id})")
        except ValueError:
            print(f"ℹ️  User {username} already exists")
    
    # List all users
    print("\n📋 All Registered Users:")
    users = manager.list_users()
    for user in users:
        print(f"  • {user['username']} ({user['full_name']}) - {user['skill_level']}")


def demo_user_preferences():
    """Demo 2: Set user preferences"""
    print("\n" + "="*70)
    print("DEMO 2: USER PREFERENCES")
    print("="*70)
    
    manager = UserManager()
    user = manager.get_user("virat_kohli")
    
    if user:
        manager.set_user_preferences(
            user_id=user["user_id"],
            feedback_style="detailed",
            focus_shots=["Cover Drive", "Straight Drive", "Hook"],
            practice_frequency="daily"
        )
        print(f"✅ Set preferences for {user['full_name']}")
        print("   • Feedback Style: Detailed")
        print("   • Focus Shots: Cover Drive, Straight Drive, Hook")
        print("   • Practice Frequency: Daily")
        
        prefs = manager.get_user_preferences(user["user_id"])
        print(f"\n📋 Retrieved Preferences:\n{prefs}")


def demo_recording_predictions():
    """Demo 3: Record predictions and feedback"""
    print("\n" + "="*70)
    print("DEMO 3: RECORDING PREDICTIONS AND FEEDBACK")
    print("="*70)
    
    manager = UserManager()
    analytics = AnalyticsTracker()
    user = manager.get_user("virat_kohli")
    
    if not user:
        print("❌ User not found. Run demo 1 first.")
        return
    
    # Simulate multiple predictions
    test_data = [
        ("Cover Drive", 0.95, "Cover Drive", True),
        ("Straight Drive", 0.92, "Straight Drive", True),
        ("Hook", 0.78, "Hook", True),
        ("Pull", 0.85, "Pull", False),  # Wrong prediction
        ("Square Cut", 0.89, "Square Cut", True),
        ("Sweep", 0.72, "Sweep", False),  # Wrong prediction
        ("Cover Drive", 0.91, "Cover Drive", True),
        ("Lofted Offside", 0.68, "Upper Cut", False),  # Confused predictions
    ]
    
    print(f"Recording {len(test_data)} predictions for {user['full_name']}...")
    
    for predicted_shot, confidence, actual_shot, is_correct in test_data:
        # Record prediction
        pred_id = analytics.record_prediction(
            user_id=user["user_id"],
            video_path=f"/demo/video_{actual_shot.replace(' ', '_')}.mp4",
            predicted_shot=predicted_shot,
            confidence=confidence,
            top_k_predictions={
                predicted_shot: confidence,
                actual_shot: 1 - confidence
            }
        )
        
        # Record feedback
        analytics.record_feedback(
            prediction_id=pred_id,
            actual_shot=actual_shot,
            is_correct=is_correct
        )
        
        status = "✅" if is_correct else "❌"
        print(f"  {status} Predicted: {predicted_shot}, Actual: {actual_shot}")
    
    print(f"\n✅ Recorded {len(test_data)} predictions")


def demo_analytics_stats():
    """Demo 4: View analytics and statistics"""
    print("\n" + "="*70)
    print("DEMO 4: ANALYTICS AND STATISTICS")
    print("="*70)
    
    manager = UserManager()
    analytics = AnalyticsTracker()
    user = manager.get_user("virat_kohli")
    
    if not user:
        print("❌ User not found. Run demos 1-3 first.")
        return
    
    stats = analytics.get_user_stats(user["user_id"])
    
    print(f"\n📊 STATISTICS FOR {user['full_name'].upper()}")
    print(f"{'='*70}")
    print(f"Total Predictions: {stats['total_predictions']}")
    
    if stats["shot_statistics"]:
        print(f"\n{'Shot':<20} {'Attempts':<12} {'Correct':<12} {'Accuracy':<12}")
        print("-" * 56)
        
        for shot, data in sorted(stats["shot_statistics"].items(), key=lambda x: x[1]["accuracy"], reverse=True):
            print(
                f"{shot:<20} "
                f"{data['total_attempts']:<12} "
                f"{data['correct_predictions']:<12} "
                f"{data['accuracy']:.1f}%"
            )
    
    if stats["strongest_shots"]:
        print(f"\n✅ STRONGEST SHOTS:")
        for i, (shot, data) in enumerate(stats["strongest_shots"], 1):
            print(f"  {i}. {shot} - {data['accuracy']:.1f}%")
    
    if stats["weakest_shots"]:
        print(f"\n⚠️  AREAS FOR IMPROVEMENT:")
        for i, (shot, data) in enumerate(stats["weakest_shots"], 1):
            print(f"  {i}. {shot} - {data['accuracy']:.1f}%")


def demo_improvement_trajectory():
    """Demo 5: Track improvement over time"""
    print("\n" + "="*70)
    print("DEMO 5: IMPROVEMENT TRAJECTORY")
    print("="*70)
    
    manager = UserManager()
    analytics = AnalyticsTracker()
    user = manager.get_user("virat_kohli")
    
    if not user:
        print("❌ User not found. Run demos 1-3 first.")
        return
    
    trajectory = analytics.get_improvement_trajectory(user["user_id"], days=30)
    
    print(f"\n📈 IMPROVEMENT OVER {trajectory['period_days']} DAYS")
    
    if trajectory["trajectory"]:
        print(f"\n{'Date':<12} {'Attempts':<12} {'Accuracy':<12} {'Avg Conf':<12}")
        print("-" * 48)
        
        for point in trajectory["trajectory"]:
            print(
                f"{point['date']:<12} "
                f"{point['attempts']:<12} "
                f"{point['accuracy']:.1f}% {point['avg_confidence']:<8.3f}"
            )
    else:
        print("No trajectory data available (all records from today)")


def demo_personalized_coach():
    """Demo 6: Personalized coaching feedback"""
    print("\n" + "="*70)
    print("DEMO 6: PERSONALIZED COACHING FEEDBACK")
    print("="*70)
    
    manager = UserManager()
    user = manager.get_user("virat_kohli")
    
    if not user:
        print("❌ User not found. Run demos 1-3 first.")
        return
    
    coach = PersonalizedCoach(manager)
    
    # Session feedback
    print("\n🎯 SESSION FEEDBACK:")
    session_feedback = coach.get_session_feedback(user["user_id"], recent_predictions=5)
    
    print(f"Hey {session_feedback['user_name']}!")
    print(f"Session Accuracy: {session_feedback['session_accuracy']}%")
    print(f"Shots Analyzed: {session_feedback['shots_analyzed']}")
    print(f"\n{session_feedback['session_summary']}")
    
    if session_feedback["recommendations"]:
        print("\n💡 Recommendations:")
        for rec in session_feedback["recommendations"]:
            print(f"  • {rec}")
    
    if session_feedback["technical_tips"]:
        print("\n📚 Technical Tips:")
        for shot, tip in list(session_feedback["technical_tips"].items())[:3]:
            print(f"  {shot}: {tip}")


def demo_comprehensive_report():
    """Demo 7: Comprehensive coaching report"""
    print("\n" + "="*70)
    print("DEMO 7: COMPREHENSIVE COACHING REPORT")
    print("="*70)
    
    manager = UserManager()
    user = manager.get_user("virat_kohli")
    
    if not user:
        print("❌ User not found. Run demos 1-3 first.")
        return
    
    coach = PersonalizedCoach(manager)
    report = coach.get_overall_coaching_report(user["user_id"])
    
    print_coaching_report(report)


def demo_weak_shots_identification():
    """Demo 8: Identify weak shots requiring practice"""
    print("\n" + "="*70)
    print("DEMO 8: WEAK SHOTS IDENTIFICATION")
    print("="*70)
    
    manager = UserManager()
    analytics = AnalyticsTracker()
    user = manager.get_user("virat_kohli")
    
    if not user:
        print("❌ User not found. Run demos 1-3 first.")
        return
    
    weak_shots = analytics.get_weak_shots(user["user_id"], threshold=0.75)
    
    print(f"\n⚠️  SHOTS NEEDING PRACTICE (accuracy < 75%):")
    if weak_shots:
        for i, shot in enumerate(weak_shots, 1):
            print(f"  {i}. {shot}")
    else:
        print("  No weak shots identified. Great performance!")


def main():
    """Run all demos"""
    print("\n" + "="*70)
    print("CRICKET COACH PERSONALIZATION SYSTEM - DEMO")
    print("="*70)
    
    print("\nThis demo will walk through the complete personalization workflow:")
    print("  1. Create and manage users")
    print("  2. Set user preferences")
    print("  3. Record predictions and feedback")
    print("  4. View analytics and statistics")
    print("  5. Track improvement over time")
    print("  6. Get personalized session feedback")
    print("  7. Generate comprehensive coaching reports")
    print("  8. Identify weak shots for practice")
    
    input("\nPress Enter to start the demo...")
    
    try:
        demo_user_creation()
        input("\nPress Enter to continue...")
        
        demo_user_preferences()
        input("\nPress Enter to continue...")
        
        demo_recording_predictions()
        input("\nPress Enter to continue...")
        
        demo_analytics_stats()
        input("\nPress Enter to continue...")
        
        demo_improvement_trajectory()
        input("\nPress Enter to continue...")
        
        demo_personalized_coach()
        input("\nPress Enter to continue...")
        
        demo_comprehensive_report()
        input("\nPress Enter to continue...")
        
        demo_weak_shots_identification()
        
        print("\n" + "="*70)
        print("✅ DEMO COMPLETED SUCCESSFULLY")
        print("="*70)
        print("\nNext Steps:")
        print("  • Use 'python src/coach_cli.py --help' for CLI commands")
        print("  • Run 'python src/predict_personalized.py <username> <video> --feedback'")
        print("  • View reports with 'python src/coach_cli.py report <username>'")
        print("\n" + "="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
