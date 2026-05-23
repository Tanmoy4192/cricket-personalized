"""CLI tool for managing users and viewing personalized coaching reports."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from analytics import AnalyticsTracker
from personalized_coach import PersonalizedCoach, print_coaching_report
from user_manager import UserManager


def cmd_user_create(args) -> None:
    """Create a new user."""
    manager = UserManager()
    try:
        user_id = manager.create_user(
            username=args.username,
            email=args.email,
            full_name=args.name,
            skill_level=args.skill_level,
        )
        print(f"✅ User '{args.username}' created successfully! (ID: {user_id})")
    except ValueError as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


def cmd_user_list(args) -> None:
    """List all users."""
    manager = UserManager()
    users = manager.list_users()
    
    if not users:
        print("No users registered yet.")
        return
    
    print("\n" + "=" * 80)
    print(f"{'Username':<20} {'Full Name':<25} {'Skill Level':<15} {'Created':<20}")
    print("=" * 80)
    
    for user in users:
        print(
            f"{user['username']:<20} "
            f"{user['full_name'] or 'N/A':<25} "
            f"{user['skill_level']:<15} "
            f"{user['created_at'][:10]:<20}"
        )
    print("=" * 80 + "\n")


def cmd_user_delete(args) -> None:
    """Delete a user."""
    manager = UserManager()
    if manager.delete_user(args.username):
        print(f"✅ User '{args.username}' deleted successfully.")
    else:
        print(f"❌ User '{args.username}' not found.")
        sys.exit(1)


def cmd_user_preferences(args) -> None:
    """Set user preferences."""
    manager = UserManager()
    user = manager.get_user(args.username)
    
    if not user:
        print(f"❌ User '{args.username}' not found.")
        sys.exit(1)
    
    focus_shots = args.focus_shots.split(",") if args.focus_shots else None
    
    manager.set_user_preferences(
        user_id=user["user_id"],
        feedback_style=args.feedback_style,
        focus_shots=focus_shots,
        practice_frequency=args.frequency,
    )
    
    print(f"✅ Preferences updated for '{args.username}'")
    print(f"   Feedback Style: {args.feedback_style or 'default'}")
    if focus_shots:
        print(f"   Focus Shots: {', '.join(focus_shots)}")
    print(f"   Practice Frequency: {args.frequency or 'default'}")


def cmd_show_report(args) -> None:
    """Show personalized coaching report for a user."""
    manager = UserManager()
    user = manager.get_user(args.username)
    
    if not user:
        print(f"❌ User '{args.username}' not found.")
        sys.exit(1)
    
    coach = PersonalizedCoach(manager)
    report = coach.get_overall_coaching_report(user["user_id"])
    print_coaching_report(report)


def cmd_show_session(args) -> None:
    """Show session feedback for a user."""
    manager = UserManager()
    user = manager.get_user(args.username)
    
    if not user:
        print(f"❌ User '{args.username}' not found.")
        sys.exit(1)
    
    coach = PersonalizedCoach(manager)
    feedback = coach.get_session_feedback(user["user_id"], recent_predictions=args.recent)
    
    print("\n" + "=" * 70)
    print("SESSION FEEDBACK")
    print("=" * 70)
    
    print(f"\nHey {feedback['user_name']}!")
    print(f"Shots Analyzed: {feedback['shots_analyzed']}")
    print(f"Session Accuracy: {feedback['session_accuracy']}%")
    
    print(f"\n{feedback['session_summary']}")
    
    if feedback['predictions']:
        print("\nRecent Predictions:")
        for pred in feedback['predictions']:
            status = "✅" if pred.get('correct') else "❌" if pred.get('correct') is False else "❓"
            print(f"  {status} {pred['shot']}: {pred['confidence']:.1%}")
    
    if feedback["recommendations"]:
        print("\n💡 Recommendations:")
        for rec in feedback["recommendations"]:
            print(f"  • {rec}")
    
    if feedback["technical_tips"]:
        print("\n📚 Technical Tips:")
        for shot, tip in feedback["technical_tips"].items():
            print(f"  {shot}: {tip}")
    
    print("\n" + "=" * 70 + "\n")


def cmd_show_stats(args) -> None:
    """Show user statistics."""
    manager = UserManager()
    user = manager.get_user(args.username)
    
    if not user:
        print(f"❌ User '{args.username}' not found.")
        sys.exit(1)
    
    analytics = AnalyticsTracker()
    stats = analytics.get_user_stats(user["user_id"], days=args.days)
    trajectory = analytics.get_improvement_trajectory(user["user_id"], days=args.days)
    
    print("\n" + "=" * 70)
    print(f"STATISTICS FOR {args.username.upper()}")
    print("=" * 70)
    
    print(f"\nTotal Predictions: {stats['total_predictions']}")
    
    if stats["shot_statistics"]:
        print("\n📊 SHOT-BY-SHOT BREAKDOWN:")
        print(f"{'Shot':<20} {'Attempts':<12} {'Correct':<12} {'Accuracy':<12}")
        print("-" * 56)
        
        for shot, data in sorted(stats["shot_statistics"].items(), key=lambda x: x[1]["accuracy"], reverse=True):
            print(
                f"{shot:<20} "
                f"{data['total_attempts']:<12} "
                f"{data['correct_predictions']:<12} "
                f"{data['accuracy']:.1f}%"
            )
    
    if stats["strongest_shots"]:
        print(f"\n✅ STRONGEST SHOTS (Top 3):")
        for i, (shot, data) in enumerate(stats["strongest_shots"], 1):
            print(f"  {i}. {shot} - {data['accuracy']:.1f}% accuracy")
    
    if stats["weakest_shots"]:
        print(f"\n⚠️  WEAKEST SHOTS (Bottom 3):")
        for i, (shot, data) in enumerate(stats["weakest_shots"], 1):
            print(f"  {i}. {shot} - {data['accuracy']:.1f}% accuracy")
    
    if trajectory["trajectory"]:
        print(f"\n📈 IMPROVEMENT TRAJECTORY ({args.days} days):")
        print(f"{'Date':<12} {'Attempts':<12} {'Accuracy':<12}")
        print("-" * 36)
        for point in trajectory["trajectory"]:
            print(
                f"{point['date']:<12} "
                f"{point['attempts']:<12} "
                f"{point['accuracy']:.1f}%"
            )
    
    print("\n" + "=" * 70 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cricket Coach - Personalized Coaching System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create a new user
  python coach_cli.py user create virat_kohli --name "Virat Kohli" --skill-level expert
  
  # List all users
  python coach_cli.py user list
  
  # Set user preferences
  python coach_cli.py user preferences virat_kohli --focus-shots "Cover Drive,Straight Drive" --frequency daily
  
  # Show coaching report
  python coach_cli.py report virat_kohli
  
  # Show session feedback
  python coach_cli.py session virat_kohli --recent 10
  
  # Show statistics
  python coach_cli.py stats virat_kohli --days 30
        """,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # User subcommand
    user_parser = subparsers.add_parser("user", help="User management")
    user_subparsers = user_parser.add_subparsers(dest="user_command", help="User command")
    
    # User create
    user_create = user_subparsers.add_parser("create", help="Create new user")
    user_create.add_argument("username", help="Username")
    user_create.add_argument("--email", default=None, help="Email address")
    user_create.add_argument("--name", default=None, help="Full name")
    user_create.add_argument("--skill-level", default="beginner", choices=["beginner", "intermediate", "advanced", "expert"], help="Skill level")
    user_create.set_defaults(func=cmd_user_create)
    
    # User list
    user_list = user_subparsers.add_parser("list", help="List all users")
    user_list.set_defaults(func=cmd_user_list)
    
    # User delete
    user_delete = user_subparsers.add_parser("delete", help="Delete user")
    user_delete.add_argument("username", help="Username")
    user_delete.set_defaults(func=cmd_user_delete)
    
    # User preferences
    user_prefs = user_subparsers.add_parser("preferences", help="Set user preferences")
    user_prefs.add_argument("username", help="Username")
    user_prefs.add_argument("--feedback-style", choices=["brief", "detailed", "motivational"], help="Feedback style")
    user_prefs.add_argument("--focus-shots", help="Comma-separated list of shots to focus on")
    user_prefs.add_argument("--frequency", help="Practice frequency (e.g., 'daily', '3-4 times per week')")
    user_prefs.set_defaults(func=cmd_user_preferences)
    
    # Report command
    report_parser = subparsers.add_parser("report", help="Show coaching report")
    report_parser.add_argument("username", help="Username")
    report_parser.set_defaults(func=cmd_show_report)
    
    # Session command
    session_parser = subparsers.add_parser("session", help="Show session feedback")
    session_parser.add_argument("username", help="Username")
    session_parser.add_argument("--recent", type=int, default=5, help="Number of recent predictions to analyze")
    session_parser.set_defaults(func=cmd_show_session)
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show user statistics")
    stats_parser.add_argument("username", help="Username")
    stats_parser.add_argument("--days", type=int, default=None, help="Filter by last N days")
    stats_parser.set_defaults(func=cmd_show_stats)
    
    args = parser.parse_args()
    
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
