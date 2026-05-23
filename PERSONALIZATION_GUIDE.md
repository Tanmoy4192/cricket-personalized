# Personalized Cricket Coach Implementation Guide

## Overview

This personalization framework transforms your cricket shot classifier into a comprehensive personalized coaching system. It tracks individual player performance, provides targeted feedback, and generates customized training plans based on their strengths and weaknesses.

## Architecture

### Components

```
┌─────────────────────────────────────────────────────────────┐
│               User Management (user_manager.py)              │
│  - User profiles with skill levels                           │
│  - User preferences (feedback style, focus areas)            │
│  - Multi-user support                                        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│           Analytics & Tracking (analytics.py)               │
│  - Record predictions per user                              │
│  - Store correctness feedback                               │
│  - Calculate accuracy metrics per shot type                 │
│  - Track improvement trajectory                             │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│        Personalized Coaching (personalized_coach.py)        │
│  - Generate session feedback                                │
│  - Identify weak/strong areas                               │
│  - Create personalized training plans                       │
│  - Motivational insights & recommendations                  │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│     Prediction with User Tracking (predict_personalized.py) │
│  - Predict shots with confidence scores                     │
│  - Auto-track predictions per user                          │
│  - Show real-time feedback                                  │
│  - Record accuracy for training plan generation             │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│         CLI Coach Tool (coach_cli.py)                        │
│  - User management (create, list, delete)                   │
│  - View coaching reports & statistics                       │
│  - Set user preferences                                     │
│  - Session feedback & performance tracking                  │
└─────────────────────────────────────────────────────────────┘
```

### Database Schema

**Users Table**
```
user_id | username | email | full_name | skill_level | created_at
```

**Preferences Table**
```
user_id | feedback_style | focus_shots | practice_frequency
```

**Predictions Table**
```
prediction_id | user_id | video_path | predicted_shot | confidence | top_k_predictions
```

**Feedback Table**
```
feedback_id | prediction_id | actual_shot | is_correct | user_feedback
```

**Performance Metrics Table**
```
metric_id | user_id | shot_type | total_attempts | correct_predictions | avg_confidence
```

## Quick Start

### 1. Create a User

```bash
python src/coach_cli.py user create virat_kohli \
    --name "Virat Kohli" \
    --email "virat@cricket.com" \
    --skill-level expert
```

### 2. Record a Prediction with User Tracking

```bash
# Record prediction and show feedback
python src/predict_personalized.py virat_kohli path/to/shot.mp4 --feedback

# Record prediction with correctness (for accuracy tracking)
python src/predict_personalized.py virat_kohli path/to/shot.mp4 \
    --actual-shot "Cover Drive" \
    --feedback
```

### 3. Set User Preferences

```bash
python src/coach_cli.py user preferences virat_kohli \
    --focus-shots "Cover Drive,Straight Drive,Hook" \
    --frequency "daily" \
    --feedback-style detailed
```

### 4. View Coaching Reports

```bash
# Comprehensive coaching report
python src/coach_cli.py report virat_kohli

# Session feedback (last 5 predictions)
python src/coach_cli.py session virat_kohli --recent 5

# Performance statistics
python src/coach_cli.py stats virat_kohli --days 30
```

## Usage Workflows

### Workflow 1: Single Shot Analysis

```python
from predict_personalized import main
import sys

sys.argv = [
    "predict_personalized.py",
    "player_name",
    "video.mp4",
    "--feedback",
    "--actual-shot", "Cover Drive"
]

main()
```

Output:
- Prediction with confidence
- Correctness validation
- Session feedback
- Technical tips

### Workflow 2: Batch Processing with User Tracking

```python
import glob
from pathlib import Path
from user_manager import UserManager
from analytics import AnalyticsTracker
from personalized_coach import PersonalizedCoach
import subprocess

username = "virat_kohli"
video_dir = Path("data/practice_videos")

# Process all videos
for video in glob.glob(str(video_dir / "*.mp4")):
    subprocess.run([
        "python", "src/predict_personalized.py",
        username, video,
        "--feedback"
    ])

# Show final report
subprocess.run([
    "python", "src/coach_cli.py", "report", username
])
```

### Workflow 3: Multi-Player Tracking (Team Scenario)

```python
from user_manager import UserManager
from analytics import AnalyticsTracker
from personalized_coach import PersonalizedCoach

# Create users for team
manager = UserManager()
team = ["virat_kohli", "ms_dhoni", "hardik_pandya", "virat_shikhar"]

for player in team:
    try:
        manager.create_user(player, full_name=player.replace("_", " ").title())
    except ValueError:
        pass  # User already exists

# Generate team coaching report
for player in team:
    user = manager.get_user(player)
    coach = PersonalizedCoach(manager)
    report = coach.get_overall_coaching_report(user["user_id"])
    print(f"\n{'='*70}")
    print(f"REPORT: {player.upper()}")
    print(f"{'='*70}")
    print(f"Overall Accuracy: {report['overall_statistics']['overall_accuracy']}%")
    print(f"Weak Areas: {', '.join(report['weak_shots_requiring_practice'])}")
```

## Personalization Features

### 1. User Profiles
- Track skill level (beginner, intermediate, advanced, expert)
- Store personal preferences
- Multi-user support

### 2. Performance Tracking
- Per-shot accuracy metrics
- Confidence score tracking
- Temporal improvement analysis

### 3. Intelligent Feedback Generation

**Session Feedback** (Real-time after each prediction):
- Current session accuracy
- Predictions summary
- Technical tips for executed shots
- Quick recommendations

**Overall Coaching Report** (Comprehensive analysis):
- Overall accuracy and shot breakdown
- Strong areas (top 3 shots)
- Weak areas requiring practice
- Personalized training plan
- 30-day improvement trajectory
- Motivational insights

### 4. Adaptive Training Plans

Training plans are customized based on:
- User's weak shots (bottom 3)
- User's skill level
- User's practice frequency preference
- Focus areas specified in preferences

Example training plan structure:
```
📋 Training Plan
├── Frequency: Daily (based on preference)
├── Focus Areas: [Shot 1, Shot 2, Shot 3] (weakest shots)
└── Daily Routine:
    ├── Warm-up (5 min) - All shots
    ├── Main Training (20 min) - Focus on top 2 weak shots
    ├── Targeted Work (10 min) - Intensive on weakest shot
    └── Cool-down (5 min) - Defense & footwork
```

### 5. Shot Categories for Insights

System groups shots by category for better insights:
- **Aggressive**: Lofted Legside, Lofted Offside, Upper Cut, Hook
- **Ground Play**: Cover Drive, Straight Drive, Pull, Square Cut
- **Defensive**: Defensive, Late Cut
- **Sweeps**: Sweep, Reverse Sweep, Scoop
- **Down the Line**: Down The Wicket

## Integration with Existing Pipeline

### Minimal Changes to predict.py

You can either:

**Option 1**: Use the new `predict_personalized.py` (recommended)
```bash
python src/predict_personalized.py username video.mp4 --feedback
```

**Option 2**: Keep using predict.py, add manual tracking:
```python
# After getting prediction
from analytics import AnalyticsTracker

tracker = AnalyticsTracker()
prediction_id = tracker.record_prediction(
    user_id=user_id,
    video_path=str(video_path),
    predicted_shot=predicted_shot,
    confidence=confidence,
    top_k_predictions=top_k_dict
)
```

## Advanced Usage

### Custom Feedback Generation

```python
from personalized_coach import PersonalizedCoach
from user_manager import UserManager

coach = PersonalizedCoach()
user = UserManager().get_user("virat_kohli")

# Get weak shots
weak_shots = tracker.get_weak_shots(user["user_id"], threshold=0.65)

# Get improvement trajectory
trajectory = tracker.get_improvement_trajectory(
    user["user_id"],
    shot_type="Cover Drive",
    days=14
)

# Generate custom feedback
custom_feedback = f"""
Based on your last 14 days of training:
- Your Cover Drive accuracy: {trajectory['trajectory'][-1]['accuracy']}%
- Trend: {'Improving' if trajectory['trajectory'][-1]['accuracy'] > trajectory['trajectory'][0]['accuracy'] else 'Needs focus'}
"""
```

### Export User Data

```python
import json
from analytics import AnalyticsTracker

tracker = AnalyticsTracker()
stats = tracker.get_user_stats(user_id=1)

# Export as JSON
with open("user_data.json", "w") as f:
    json.dump(stats, f, indent=2)
```

## Metrics Tracked

### Per-Shot Metrics
- `total_attempts`: How many times player executed this shot
- `correct_predictions`: Model predictions that matched actual shot
- `accuracy`: correct_predictions / total_attempts
- `avg_confidence`: Average confidence when predicting this shot

### User-Level Metrics
- `total_predictions`: Total shots recorded
- `overall_accuracy`: Sum of correct predictions / total predictions
- `shot_breakdown`: Performance on each of 15 shot types
- `improvement_trajectory`: Daily accuracy over specified period

## Performance Optimization Tips

1. **Batch User Creation**: Create all users before season starts
2. **Regular Analytics Updates**: Run `coach_cli.py report` weekly to track trends
3. **Focus on Weak Areas**: Use personalized plan to prioritize training
4. **Session Reviews**: Use `--feedback` flag after each session for real-time insights

## Troubleshooting

### User Not Found
```bash
# Check if user exists
python src/coach_cli.py user list

# Create user if missing
python src/coach_cli.py user create username
```

### No Statistics Available
```
Ensure predictions have been recorded with feedback:
python src/predict_personalized.py username video.mp4 --actual-shot "Shot Type"
```

### Database Errors
```
Delete and reinitialize:
rm data/user_data.db
python src/coach_cli.py user list  # Recreates database
```

## Example Coaching Report Output

```
======================================================================
PERSONALIZED COACHING REPORT: Virat Kohli
======================================================================

Skill Level: EXPERT
Overall Accuracy: 82.5%
Total Predictions: 240

📊 SHOT BREAKDOWN:
  Cover Drive: 88.9% (16/18 correct)
  Straight Drive: 85.7% (18/21 correct)
  Pull: 78.6% (11/14 correct)
  Hook: 72.2% (13/18 correct)
  ...

✅ STRONG AREAS: Cover Drive, Straight Drive, Pull
⚠️  WEAK AREAS: Hook, Scoop, Reverse Sweep

🎯 PRIORITY PRACTICE AREAS:
  • Hook
  • Scoop
  • Reverse Sweep

📈 TRAINING PLAN:
  Frequency: Daily
  Focus Areas: Hook, Scoop, Reverse Sweep
  Daily Routine:
    - Warm-up: 5 min (All shots - low intensity)
    - Main Training: 20 min (Hook, Scoop)
    - Targeted Work: 10 min (Hook intensive)
    - Cool-down: 5 min (Defense and footwork)

💪 MOTIVATION:
  You're playing like a pro! Keep up the excellent work. Great improvement!
  Your accuracy has increased by 8.5% over the period.

======================================================================
```

## Next Steps

1. **Deploy with Web Interface**: Create Flask/FastAPI app with React frontend
2. **Mobile App**: Build mobile interface for on-field coaching
3. **Video Annotations**: Add visual feedback overlays on prediction videos
4. **Advanced Analytics**: Machine learning for pattern detection
5. **Team Management**: Coach dashboard for managing multiple players
6. **Social Features**: Share achievements, compare with teammates
