# Personalization System - Quick Reference & Integration Guide

## System Architecture

```
Input: User + Video
    ↓
[Pose Extraction] (YOLOv8)
    ↓
[Shot Classification] (Transformer Model)
    ↓
[User Tracking] (Analytics DB)
    ↓
[Personalized Feedback] (Coach Engine)
    ↓
Output: Prediction + Coaching Insights + Training Plan
```

## File Structure

```
cricket-classifier/
├── src/
│   ├── user_manager.py          # User profile management
│   ├── analytics.py             # Performance tracking
│   ├── personalized_coach.py    # Feedback generation
│   ├── predict_personalized.py  # Enhanced inference with tracking
│   ├── coach_cli.py             # Command-line interface
│   ├── model.py                 # Transformer model (unchanged)
│   ├── dataset.py               # Dataset utilities (unchanged)
│   ├── train.py                 # Training script (unchanged)
│   └── predict.py               # Original inference (unchanged)
├── data/
│   ├── user_data.db             # SQLite database (auto-created)
│   ├── poses/
│   ├── clips/
│   └── splits/
├── scripts/
│   ├── demo_personalization.py  # Complete workflow demo
│   └── [other scripts...]
└── PERSONALIZATION_GUIDE.md     # Comprehensive guide
```

## Quick Commands

### User Management
```bash
# Create user
python src/coach_cli.py user create username --name "Full Name" --skill-level expert

# List users
python src/coach_cli.py user list

# Delete user
python src/coach_cli.py user delete username
```

### Predictions with Tracking
```bash
# Simple prediction
python src/predict_personalized.py username video.mp4

# With real-time feedback
python src/predict_personalized.py username video.mp4 --feedback

# With accuracy tracking
python src/predict_personalized.py username video.mp4 --actual-shot "Shot Type" --feedback
```

### View Reports
```bash
# Comprehensive coaching report
python src/coach_cli.py report username

# Session feedback (recent predictions)
python src/coach_cli.py session username --recent 10

# Performance statistics
python src/coach_cli.py stats username --days 30
```

## Integration Patterns

### Pattern 1: Minimal Integration (Keep existing code)
Use original `predict.py` as-is, add tracking after:

```python
from src.analytics import AnalyticsTracker

# After prediction...
tracker = AnalyticsTracker()
pred_id = tracker.record_prediction(
    user_id=user_id,
    video_path=str(video_path),
    predicted_shot=predicted_shot,
    confidence=confidence,
    top_k_predictions=top_k_dict
)
```

### Pattern 2: Full Integration (Recommended)
Replace prediction calls with personalized version:

```bash
# Before
python src/predict.py video.mp4 --topk 3

# After
python src/predict_personalized.py username video.mp4 --feedback
```

### Pattern 3: Programmatic Usage
```python
from src.user_manager import UserManager
from src.analytics import AnalyticsTracker
from src.personalized_coach import PersonalizedCoach

# Setup
manager = UserManager()
analytics = AnalyticsTracker()
coach = PersonalizedCoach(manager, analytics)

# Get user
user = manager.get_user("virat_kohli")

# Record prediction
pred_id = analytics.record_prediction(
    user_id=user["user_id"],
    video_path="video.mp4",
    predicted_shot="Cover Drive",
    confidence=0.95,
    top_k_predictions={"Cover Drive": 0.95, "Straight Drive": 0.04}
)

# Record feedback
analytics.record_feedback(pred_id, actual_shot="Cover Drive", is_correct=True)

# Get insights
session_feedback = coach.get_session_feedback(user["user_id"])
overall_report = coach.get_overall_coaching_report(user["user_id"])
```

## Database Initialization

Database is **automatically created** on first use. Manual init if needed:

```python
from src.user_manager import UserManager
from src.analytics import AnalyticsTracker

# Both auto-initialize on instantiation
manager = UserManager()
analytics = AnalyticsTracker()
```

Database file: `data/user_data.db` (SQLite)

## Key Concepts

### User Skill Levels
- `beginner`: Just starting cricket
- `intermediate`: Some experience
- `advanced`: Regular player
- `expert`: Highly skilled

### Accuracy Thresholds
- Strong (> 80%): Mastered the shot
- Good (60-80%): Consistent execution
- Weak (< 60%): Needs practice

### Feedback Styles
- `brief`: Quick one-liner feedback
- `detailed`: Comprehensive analysis
- `motivational`: Emphasis on progress and encouragement

### Shot Categories
Used for intelligent insights:
- **Aggressive**: Lofted shots, Hook, Upper Cut
- **Ground Play**: Drives, Pull, Square Cut
- **Defensive**: Defensive, Late Cut
- **Sweeps**: Sweep, Reverse Sweep, Scoop
- **Down the Line**: Down The Wicket

## Performance Metrics Explained

### Per-Shot Metrics
```
Accuracy = (Correct Predictions / Total Attempts) × 100

Example:
  Player attempts Cover Drive 20 times
  Model predicts it correctly 18 times
  Accuracy = (18/20) × 100 = 90%
```

### User-Level Metrics
```
Overall Accuracy = (Total Correct / Total Predictions) × 100

Example:
  Player has 100 predictions across all shots
  Model is correct on 82 of them
  Overall Accuracy = 82%
```

### Confidence Score
```
Confidence: Model's probability for predicted class (0 to 1)

0.95 = Very confident (95% probability)
0.65 = Moderately confident (65% probability)
0.50 = Uncertain (50/50)
```

## Personalization Elements

### 1. Weak Shot Identification
- Automatically finds shots with accuracy < threshold (default 60%)
- Requires minimum 3 attempts to avoid false positives
- Forms basis of training recommendations

### 2. Improvement Tracking
- Daily accuracy trends over specified period (default 30 days)
- Identifies improvement or decline patterns
- Informs motivational messages

### 3. Personalized Training Plans
Customized based on:
- Top 3 weakest shots (focus areas)
- User's practice frequency preference
- Skill level
- Shot categories

Example plan for Virat Kohli:
```
Focus Areas: [Hook, Scoop, Reverse Sweep]
Frequency: Daily
Daily Routine:
  - Warm-up (5 min): All shots
  - Main (20 min): Hook + Scoop practice
  - Targeted (10 min): Hook-specific drills
  - Cool-down (5 min): Defense + footwork
```

### 4. Technical Tips
- Shot-specific coaching advice
- Curated based on shots in current session
- Actionable and technique-focused

## Usage Scenarios

### Scenario 1: Individual Training
```
Player records shot → Real-time feedback → Tracks progress
→ Weekly coaching report → Adjusted training plan
```

### Scenario 2: Team Coaching
```
Coach creates players → Reviews team reports → Identifies
→ Common weak areas → Creates team training focus
```

### Scenario 3: Performance Analysis
```
Player with historical data → Generates 30-day trajectory
→ Identifies improvement patterns → Motivational insights
→ Next-level training plan
```

### Scenario 4: Batch Video Processing
```
Process all team practice videos → Auto-track all players
→ Generate team-wide insights → Personalized feedback per player
```

## Troubleshooting

### Issue: "User not found"
```bash
# List existing users
python src/coach_cli.py user list

# Create if missing
python src/coach_cli.py user create username
```

### Issue: "No data available"
```bash
# Ensure predictions are recorded with feedback
python src/predict_personalized.py username video.mp4 \
    --actual-shot "Shot Type" --feedback

# Check recent predictions
python src/coach_cli.py session username --recent 20
```

### Issue: "Database locked"
```
Close all running processes using analytics.py
Delete and restart: rm data/user_data.db
```

### Issue: "Import errors"
```bash
# Ensure you're in correct directory
cd /path/to/cricket-classifier/

# Run from project root
python src/coach_cli.py user list
python scripts/demo_personalization.py
```

## Performance Notes

- **Database**: SQLite (single-file, no server needed)
- **Memory**: Lightweight (full history fits in memory)
- **Scalability**: Works for 100+ players, 10000+ predictions
- **Speed**: Statistics generation < 100ms

For larger deployments, consider:
- PostgreSQL instead of SQLite
- Redis caching for frequent stats
- Background job for report generation

## Extension Ideas

1. **Web Interface**: Flask/FastAPI + React dashboard
2. **Mobile App**: Offline prediction + cloud sync
3. **Video Annotations**: Visual feedback on prediction videos
4. **Team Analytics**: Cross-player comparison & team insights
5. **Advanced ML**: Pattern detection, predictive analysis
6. **Leaderboards**: Competitive features, achievements
7. **Integration**: Export to coaching management systems

## Files Reference

### Core Modules
| File | Purpose | Key Classes/Functions |
|------|---------|----------------------|
| `user_manager.py` | User profiles | UserManager |
| `analytics.py` | Performance tracking | AnalyticsTracker |
| `personalized_coach.py` | Feedback generation | PersonalizedCoach |
| `predict_personalized.py` | Inference + tracking | main(), record_prediction() |

### CLI Tool
| File | Purpose |
|------|---------|
| `coach_cli.py` | Command-line interface for all operations |

### Demo & Examples
| File | Purpose |
|------|---------|
| `demo_personalization.py` | Complete workflow demonstration |

### Documentation
| File | Purpose |
|------|---------|
| `PERSONALIZATION_GUIDE.md` | Comprehensive guide |
| `INTEGRATION_GUIDE.md` | This file |

## Getting Started (Checklist)

- [ ] Review PERSONALIZATION_GUIDE.md
- [ ] Run `python scripts/demo_personalization.py`
- [ ] Create test user: `python src/coach_cli.py user create test_user`
- [ ] Record test prediction: `python src/predict_personalized.py test_user test_video.mp4`
- [ ] View report: `python src/coach_cli.py report test_user`
- [ ] Integrate with your workflow
- [ ] Deploy to production

---

**Questions?** Refer to PERSONALIZATION_GUIDE.md for detailed information.
