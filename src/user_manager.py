"""User profile management with SQLite backend."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "user_data.db"


class UserManager:
    """Manages user profiles and credentials."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE,
                    firebase_uid TEXT UNIQUE,
                    full_name TEXT,
                    skill_level TEXT DEFAULT 'beginner',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS preferences (
                    user_id INTEGER PRIMARY KEY,
                    feedback_style TEXT DEFAULT 'detailed',
                    focus_shots TEXT,
                    practice_frequency TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Migrate existing DBs: add firebase_uid column if missing
            try:
                conn.execute("ALTER TABLE users ADD COLUMN firebase_uid TEXT UNIQUE")
            except sqlite3.OperationalError:
                pass  # Column already exists

            conn.commit()

    def create_user(
        self,
        username: str,
        email: Optional[str] = None,
        full_name: Optional[str] = None,
        skill_level: str = "beginner",
    ) -> int:
        """Create new user. Returns user_id."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO users (username, email, full_name, skill_level)
                    VALUES (?, ?, ?, ?)
                    """,
                    (username, email, full_name, skill_level),
                )
                user_id = cursor.lastrowid
                
                # Create default preferences
                conn.execute(
                    "INSERT INTO preferences (user_id) VALUES (?)",
                    (user_id,),
                )
                conn.commit()
                return user_id
        except sqlite3.IntegrityError:
            raise ValueError(f"User '{username}' already exists")

    def get_user(self, username: str) -> Optional[dict]:
        """Get user profile by username."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        """Get user profile by user_id."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM users WHERE user_id = ?",
                (user_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_user_by_firebase_uid(self, firebase_uid: str) -> Optional[dict]:
        """Get user profile by Firebase UID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM users WHERE firebase_uid = ?",
                (firebase_uid,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_or_create_by_firebase_uid(
        self,
        firebase_uid: str,
        email: str = None,
        display_name: str = None,
    ) -> dict:
        """Find or create a user by Firebase UID.

        If found, updates email/display_name when changed.
        If not found, creates a new user with a username derived from the email.
        Returns the user dict.
        """
        user = self.get_user_by_firebase_uid(firebase_uid)

        if user:
            # Update email / display_name if they changed
            updates = {}
            if email and email != user.get("email"):
                updates["email"] = email
            if display_name and display_name != user.get("full_name"):
                updates["full_name"] = display_name
            if updates:
                updates["updated_at"] = datetime.now().isoformat()
                set_clause = ", ".join(f"{k} = ?" for k in updates)
                values = list(updates.values()) + [firebase_uid]
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute(
                        f"UPDATE users SET {set_clause} WHERE firebase_uid = ?",
                        values,
                    )
                    conn.commit()
                user = self.get_user_by_firebase_uid(firebase_uid)
            return user

        # Derive username from email
        if email:
            base = email.split("@")[0]
            base = re.sub(r"[^a-zA-Z0-9_]", "_", base).lower()
        else:
            base = "user"

        # Make unique
        candidate = base
        suffix = 1
        while True:
            existing = self.get_user(candidate)
            if not existing:
                break
            candidate = f"{base}_{suffix}"
            suffix += 1

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (username, email, firebase_uid, full_name, skill_level)
                VALUES (?, ?, ?, ?, ?)
                """,
                (candidate, email, firebase_uid, display_name, "beginner"),
            )
            user_id = cursor.lastrowid
            # Create default preferences
            conn.execute(
                "INSERT INTO preferences (user_id) VALUES (?)",
                (user_id,),
            )
            conn.commit()

        return self.get_user_by_firebase_uid(firebase_uid)

    def update_user(
        self,
        username: str,
        **kwargs,
    ) -> bool:
        """Update user profile. Returns True if successful."""
        allowed_fields = {"email", "full_name", "skill_level"}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            return False
        
        updates["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [username]
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                f"UPDATE users SET {set_clause} WHERE username = ?",
                values,
            )
            conn.commit()
            return cursor.rowcount > 0

    def set_user_preferences(
        self,
        user_id: int,
        feedback_style: Optional[str] = None,
        focus_shots: Optional[list[str]] = None,
        practice_frequency: Optional[str] = None,
    ) -> bool:
        """Set user preferences for personalized coaching."""
        with sqlite3.connect(self.db_path) as conn:
            focus_shots_json = json.dumps(focus_shots) if focus_shots else None
            conn.execute(
                """
                UPDATE preferences
                SET feedback_style = COALESCE(?, feedback_style),
                    focus_shots = COALESCE(?, focus_shots),
                    practice_frequency = COALESCE(?, practice_frequency)
                WHERE user_id = ?
                """,
                (feedback_style, focus_shots_json, practice_frequency, user_id),
            )
            conn.commit()
            return True

    def get_user_preferences(self, user_id: int) -> Optional[dict]:
        """Get user preferences for personalized coaching."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM preferences WHERE user_id = ?",
                (user_id,),
            )
            row = cursor.fetchone()
            if row:
                prefs = dict(row)
                if prefs.get("focus_shots"):
                    prefs["focus_shots"] = json.loads(prefs["focus_shots"])
                return prefs
            return None

    def list_users(self) -> list[dict]:
        """List all users."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM users ORDER BY created_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    def delete_user(self, username: str) -> bool:
        """Delete user and all associated data."""
        user = self.get_user(username)
        if not user:
            return False
        
        with sqlite3.connect(self.db_path) as conn:
            user_id = user["user_id"]
            # Delete preferences first (foreign key)
            conn.execute("DELETE FROM preferences WHERE user_id = ?", (user_id,))
            # Delete user
            conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
            conn.commit()
            return True


if __name__ == "__main__":
    manager = UserManager()
    
    # Example usage
    try:
        uid = manager.create_user("virat_kohli", email="virat@cricket.com", full_name="Virat Kohli", skill_level="expert")
        print(f"Created user: {uid}")
        
        user = manager.get_user("virat_kohli")
        print(f"User profile: {user}")
        
        manager.set_user_preferences(
            uid,
            feedback_style="detailed",
            focus_shots=["Cover Drive", "Straight Drive", "Hook"],
            practice_frequency="daily"
        )
        print(f"User preferences set")
        
    except ValueError as e:
        print(f"Error: {e}")
