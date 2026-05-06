"""Session model — records every exercise attempt and persists to disk.

A session is created when `learnforge start` runs. Each attempt is appended
immediately after the exercise so progress is never lost to Ctrl-C.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

_SESSIONS_DIR = Path(".learnforge") / "sessions"


class ExerciseAttempt(BaseModel):
    exercise_id: str
    exercise_path: str
    exercise_type: str
    title: str
    submission: str  # truncated to 500 chars to keep files small
    score: float
    passed: bool
    feedback: str
    topic: str = ""  # breadcrumb derived from folder path, e.g. "DeepLearning / Training"
    attempted_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class Session(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    started_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    exercises_dir: str = ""
    attempts: list[ExerciseAttempt] = []

    # ── Mutation ───────────────────────────────────────────────────────────

    def record(self, attempt: ExerciseAttempt) -> None:
        self.attempts.append(attempt)

    # ── Computed stats ─────────────────────────────────────────────────────

    @property
    def total(self) -> int:
        return len(self.attempts)

    @property
    def passed_count(self) -> int:
        return sum(1 for a in self.attempts if a.passed)

    @property
    def failed_count(self) -> int:
        return self.total - self.passed_count

    @property
    def average_score(self) -> float:
        if not self.attempts:
            return 0.0
        return sum(a.score for a in self.attempts) / len(self.attempts)


def save_session(session: Session, base_dir: Path = _SESSIONS_DIR) -> Path:
    """Write session JSON to disk. Called after every attempt so nothing is lost."""
    base_dir.mkdir(parents=True, exist_ok=True)
    path = base_dir / f"session_{session.session_id}.json"
    path.write_text(session.model_dump_json(indent=2), encoding="utf-8")
    return path
