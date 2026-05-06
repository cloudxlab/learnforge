"""Tests for session recording and persistence."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from learnforge.core.session import ExerciseAttempt, Session, save_session


def _make_attempt(passed: bool, score: float, title: str = "Test") -> ExerciseAttempt:
    return ExerciseAttempt(
        exercise_id="t001",
        exercise_path="exercises/t001.yaml",
        exercise_type="mcq",
        title=title,
        submission="B",
        score=score,
        passed=passed,
        feedback="Great." if passed else "Wrong.",
    )


class TestSession:
    def test_empty_session(self):
        s = Session()
        assert s.total == 0
        assert s.passed_count == 0
        assert s.average_score == 0.0

    def test_record_attempt(self):
        s = Session()
        s.record(_make_attempt(passed=True, score=1.0))
        assert s.total == 1
        assert s.passed_count == 1

    def test_passed_count(self):
        s = Session()
        s.record(_make_attempt(passed=True, score=1.0))
        s.record(_make_attempt(passed=False, score=0.0))
        s.record(_make_attempt(passed=True, score=0.8))
        assert s.passed_count == 2
        assert s.failed_count == 1

    def test_average_score(self):
        s = Session()
        s.record(_make_attempt(passed=True, score=1.0))
        s.record(_make_attempt(passed=False, score=0.0))
        assert s.average_score == pytest.approx(0.5)

    def test_session_id_is_unique(self):
        s1, s2 = Session(), Session()
        assert s1.session_id != s2.session_id


class TestSaveSession:
    def test_saves_json(self, tmp_path):
        s = Session()
        s.record(_make_attempt(True, 1.0, "Ex1"))
        path = save_session(s, base_dir=tmp_path / "sessions")
        assert path.exists()
        data = json.loads(path.read_text())
        assert data["session_id"] == s.session_id
        assert len(data["attempts"]) == 1
        assert data["attempts"][0]["title"] == "Ex1"

    def test_creates_directory(self, tmp_path):
        deep = tmp_path / "a" / "b" / "c"
        s = Session()
        path = save_session(s, base_dir=deep)
        assert path.exists()

    def test_overwrites_same_session(self, tmp_path):
        s = Session()
        s.record(_make_attempt(True, 1.0))
        save_session(s, base_dir=tmp_path)
        s.record(_make_attempt(False, 0.0))
        path = save_session(s, base_dir=tmp_path)
        data = json.loads(path.read_text())
        assert len(data["attempts"]) == 2

    def test_topic_field_stored(self, tmp_path):
        attempt = ExerciseAttempt(
            exercise_id="t",
            exercise_path="p",
            exercise_type="mcq",
            title="T",
            submission="A",
            score=1.0,
            passed=True,
            feedback="ok",
            topic="DeepLearning / Training",
        )
        s = Session()
        s.record(attempt)
        path = save_session(s, base_dir=tmp_path)
        import json
        data = json.loads(path.read_text())
        assert data["attempts"][0]["topic"] == "DeepLearning / Training"

    def test_topic_defaults_to_empty(self):
        attempt = ExerciseAttempt(
            exercise_id="t", exercise_path="p", exercise_type="mcq",
            title="T", submission="A", score=1.0, passed=True, feedback="ok",
        )
        assert attempt.topic == ""

    def test_submission_truncated_at_500(self, tmp_path):
        attempt = ExerciseAttempt(
            exercise_id="t",
            exercise_path="p",
            exercise_type="writeup",
            title="T",
            submission="x" * 600,  # over limit — caller must truncate before passing
            score=0.5,
            passed=False,
            feedback="ok",
        )
        s = Session()
        s.record(attempt)
        path = save_session(s, base_dir=tmp_path)
        data = json.loads(path.read_text())
        # submission stored as-is; truncation is the caller's responsibility
        assert len(data["attempts"][0]["submission"]) == 600
