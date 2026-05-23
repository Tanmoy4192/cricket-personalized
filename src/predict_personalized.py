"""Enhanced inference with user tracking and personalized feedback.

Pipeline: user_login -> video -> pose extraction -> prediction -> track -> personalized feedback

Usage:
    python src/predict_personalized.py virat_kohli path/to/clip.mp4
    python src/predict_personalized.py virat_kohli https://youtu.be/XXXX
    python src/predict_personalized.py virat_kohli path/to/clip.mp4 --feedback
    python src/predict_personalized.py virat_kohli path/to/clip.mp4 --feedback --actual-shot "Cover Drive"
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch

# allow local imports
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analytics import AnalyticsTracker  # noqa: E402
from model import PoseTransformer  # noqa: E402
from personalized_coach import PersonalizedCoach, print_coaching_report  # noqa: E402
from user_manager import UserManager  # noqa: E402

# reuse the pose-extraction primitives
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from extract_poses import extract_clip  # noqa: E402

try:
    from ultralytics import YOLO
except ImportError:
    sys.exit("ultralytics not installed. Run: pip install -r requirements.txt")


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CKPT = PROJECT_ROOT / "runs" / "exp_bat" / "best.pt"
DEFAULT_POSE_MODEL = "yolov8n-pose.pt"


def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def download_to_tmp(url: str, tmpdir: Path) -> Path:
    try:
        import yt_dlp
    except ImportError:
        sys.exit("yt-dlp not installed. Run: pip install -r requirements.txt")
    opts = {
        "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best",
        "merge_output_format": "mp4",
        "outtmpl": str(tmpdir / "input.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    print(f"Downloading {url} ...")
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    files = sorted(tmpdir.glob("input.*"))
    if not files:
        sys.exit("Download failed — no file produced.")
    return files[0]


def trim_clip(src: Path, start: float, end: float, dst: Path) -> Path:
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{end - start:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-an", str(dst),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ffmpeg trim failed: {r.stderr.strip()[:200]}")
    return dst


def video_duration(path: Path) -> float:
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("username", help="Username for tracking")
    ap.add_argument("video", help="Path to .mp4 OR a URL (YouTube / Drive / etc.)")
    ap.add_argument("--ckpt", default=str(DEFAULT_CKPT))
    ap.add_argument("--pose-model", default=DEFAULT_POSE_MODEL)
    ap.add_argument("--topk", type=int, default=3)
    ap.add_argument("--device", default=None)
    ap.add_argument("--start", type=float, default=None, help="Trim start in seconds")
    ap.add_argument("--end", type=float, default=None, help="Trim end in seconds")
    ap.add_argument("--keep", action="store_true", help="Keep the downloaded temp file")
    ap.add_argument("--feedback", action="store_true", help="Show personalized feedback after prediction")
    ap.add_argument("--actual-shot", default=None, help="Actual shot for accuracy tracking")
    args = ap.parse_args()

    # Initialize managers
    user_manager = UserManager()
    analytics = AnalyticsTracker()
    coach = PersonalizedCoach(user_manager, analytics)

    # Get or create user
    user = user_manager.get_user(args.username)
    if not user:
        print(f"User '{args.username}' not found. Creating new user...")
        user_id = user_manager.create_user(args.username)
        user = user_manager.get_user_by_id(user_id)
    else:
        user_id = user["user_id"]

    print(f"\n🏏 Welcome, {user['full_name'] or args.username}!")

    # resolve input -> local file, possibly trimmed
    tmpdir: Path | None = None
    if is_url(args.video):
        tmpdir = Path(tempfile.mkdtemp(prefix="predict_"))
        video_path = download_to_tmp(args.video, tmpdir)
    else:
        video_path = Path(args.video)
        if not video_path.exists():
            sys.exit(f"Video not found: {video_path}")

    if args.start is not None or args.end is not None:
        tmpdir = tmpdir or Path(tempfile.mkdtemp(prefix="predict_"))
        start = args.start or 0.0
        dur = video_duration(video_path)
        end = args.end if args.end is not None else dur
        trimmed = tmpdir / "trimmed.mp4"
        print(f"Trimming to {start:.2f}-{end:.2f}s ...")
        video_path = trim_clip(video_path, start, end, trimmed)

    dur = video_duration(video_path)
    if dur > 12:
        print(f"WARNING: clip is {dur:.1f}s long. The model was trained on ~2s clips. "
              "Predictions on long videos will be muddy — use --start/--end to trim.")

    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")

    # load classifier
    ckpt = torch.load(args.ckpt, map_location=device)
    class_index: dict[str, int] = ckpt["class_index"]
    id_to_name = {v: k for k, v in class_index.items()}
    num_classes = len(class_index)

    model = PoseTransformer(num_classes=num_classes).to(device)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()

    # extract pose sequence
    print(f"Extracting pose from {video_path.name} ...")
    pose_model = YOLO(args.pose_model)
    seq = extract_clip(video_path, pose_model)
    if seq is None:
        sys.exit("Pose extraction failed — couldn't reliably detect a batsman.")

    # forward
    x = torch.from_numpy(seq.reshape(seq.shape[0], -1)).unsqueeze(0).to(device)  # (1, T, 57)
    with torch.no_grad():
        logits = model(x)
        probs = torch.softmax(logits, dim=-1)[0]

    # get top-k
    top_k_values, top_k_indices = torch.topk(probs, min(args.topk, num_classes))
    top_k_values = top_k_values.cpu().numpy()
    top_k_indices = top_k_indices.cpu().numpy()

    print("\n" + "=" * 70)
    print(f"PREDICTION RESULTS")
    print("=" * 70)
    
    for i, (prob, idx) in enumerate(zip(top_k_values, top_k_indices)):
        shot_name = id_to_name[idx]
        confidence = float(prob)
        marker = "🎯" if i == 0 else "  "
        print(f"{marker} {i+1}. {shot_name}: {confidence:.1%}")

    predicted_shot = id_to_name[top_k_indices[0]]
    confidence = float(top_k_values[0])

    # Prepare top-k dictionary
    top_k_dict = {
        id_to_name[idx]: float(prob)
        for prob, idx in zip(top_k_values, top_k_indices)
    }

    # Record prediction
    print("\nRecording prediction...")
    prediction_id = analytics.record_prediction(
        user_id=user_id,
        video_path=str(video_path),
        predicted_shot=predicted_shot,
        confidence=confidence,
        top_k_predictions=top_k_dict,
    )

    # If actual shot provided, record feedback immediately
    if args.actual_shot:
        is_correct = args.actual_shot.strip().lower() == predicted_shot.strip().lower()
        analytics.record_feedback(
            prediction_id,
            actual_shot=args.actual_shot,
            is_correct=is_correct,
        )
        if is_correct:
            print(f"✅ Correct! You executed a {args.actual_shot} shot.")
        else:
            print(f"❌ Predicted: {predicted_shot}, Actual: {args.actual_shot}")

    # Show personalized feedback if requested
    if args.feedback:
        print("\n" + "=" * 70)
        print("SESSION FEEDBACK")
        print("=" * 70)
        feedback = coach.get_session_feedback(user_id, recent_predictions=5)
        
        print(f"\nHey {feedback['user_name']}!")
        print(f"Session Accuracy: {feedback['session_accuracy']}% ({feedback['shots_analyzed']} shots)")
        print(f"\n{feedback['session_summary']}")
        
        if feedback["recommendations"]:
            print("\n💡 Recommendations:")
            for rec in feedback["recommendations"]:
                print(f"  • {rec}")
        
        if feedback["technical_tips"]:
            print("\n📚 Technical Tips for your shots:")
            for shot, tip in feedback["technical_tips"].items():
                print(f"  {shot}: {tip}")

    # Cleanup
    if tmpdir and not args.keep:
        shutil.rmtree(tmpdir)

    print("\n" + "=" * 70)
    print("Use '--feedback' flag to see personalized coaching insights")
    print("Use '--actual-shot <name>' to record the correct shot for accuracy tracking")
    print("Run: python src/personalized_coach.py --show-report <username> for full analysis")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
