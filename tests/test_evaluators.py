"""Tests for evaluator logic — MCQ (deterministic) and stubs for AI evaluators."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from learnforge.evaluators.code import CodeEvaluator
from learnforge.evaluators.fill_blank import FillBlankEvaluator
from learnforge.evaluators.mcq import MCQEvaluator
from learnforge.evaluators.writeup import WriteupEvaluator
from learnforge.models.exercise import (
    CodeExercise,
    FillBlankExercise,
    FillBlankRubric,
    MCQExercise,
    WriteupExercise,
    WriteupRubric,
)
from learnforge.providers.base import AIProvider


# ── Test fixtures ──────────────────────────────────────────────────────────────


@pytest.fixture()
def mcq_exercise() -> MCQExercise:
    return MCQExercise(
        id="t001",
        type="mcq",
        title="Test MCQ",
        prompt="What is 2 + 2?",
        options={"A": "3", "B": "4", "C": "5", "D": "6"},
        answer="B",
    )


@pytest.fixture()
def fill_blank_exercise() -> FillBlankExercise:
    return FillBlankExercise(
        id="t002",
        type="fill_blank",
        title="Fill blank",
        prompt="The sky is ______.",
        rubric=FillBlankRubric(acceptable_patterns=["blue"], passing_threshold=0.7),
    )


@pytest.fixture()
def writeup_exercise() -> WriteupExercise:
    return WriteupExercise(
        id="t003",
        type="writeup",
        title="Explain overfitting",
        prompt="Explain overfitting.",
        rubric=WriteupRubric(min_words=5, passing_threshold=0.6),
    )


def _mock_provider(json_response: str) -> AIProvider:
    provider = MagicMock(spec=AIProvider)
    provider.complete.return_value = json_response
    return provider


# ── MCQEvaluator ───────────────────────────────────────────────────────────────


class TestMCQEvaluator:
    def setup_method(self):
        self.ev = MCQEvaluator()

    def test_correct_uppercase(self, mcq_exercise):
        r = self.ev.evaluate("B", mcq_exercise)
        assert r.passed is True
        assert r.score == 1.0

    def test_correct_lowercase(self, mcq_exercise):
        r = self.ev.evaluate("b", mcq_exercise)
        assert r.passed is True

    def test_correct_with_whitespace(self, mcq_exercise):
        r = self.ev.evaluate("  B  ", mcq_exercise)
        assert r.passed is True

    def test_wrong_answer(self, mcq_exercise):
        r = self.ev.evaluate("A", mcq_exercise)
        assert r.passed is False
        assert r.score == 0.0

    def test_feedback_contains_correct_answer(self, mcq_exercise):
        r = self.ev.evaluate("A", mcq_exercise)
        assert "B" in r.feedback

    def test_feedback_on_pass(self, mcq_exercise):
        r = self.ev.evaluate("B", mcq_exercise)
        assert "Correct" in r.feedback


# ── FillBlankEvaluator ─────────────────────────────────────────────────────────


class TestFillBlankEvaluator:
    def test_keyword_match_no_semantic(self, fill_blank_exercise):
        fill_blank_exercise.rubric.semantic_check = False
        ev = FillBlankEvaluator(_mock_provider("{}"))
        r = ev.evaluate("The answer is blue sky", fill_blank_exercise)
        assert r.passed is True

    def test_keyword_no_match(self, fill_blank_exercise):
        fill_blank_exercise.rubric.semantic_check = False
        ev = FillBlankEvaluator(_mock_provider("{}"))
        r = ev.evaluate("red", fill_blank_exercise)
        assert r.passed is False

    def test_ai_semantic_pass(self, fill_blank_exercise):
        provider = _mock_provider('{"score": 0.95, "passed": true, "feedback": "Correct."}')
        ev = FillBlankEvaluator(provider)
        r = ev.evaluate("azure", fill_blank_exercise)
        assert r.passed is True
        assert r.score == pytest.approx(0.95)

    def test_ai_semantic_fail(self, fill_blank_exercise):
        provider = _mock_provider('{"score": 0.2, "passed": false, "feedback": "Wrong."}')
        ev = FillBlankEvaluator(provider)
        r = ev.evaluate("purple", fill_blank_exercise)
        assert r.passed is False

    def test_ai_broken_json_degrades_gracefully(self, fill_blank_exercise):
        provider = _mock_provider("not json at all")
        ev = FillBlankEvaluator(provider)
        r = ev.evaluate("blue", fill_blank_exercise)
        assert r.passed is False
        assert "parse" in r.feedback.lower() or "could not" in r.feedback.lower()

    def test_threshold_respected(self, fill_blank_exercise):
        fill_blank_exercise.rubric.passing_threshold = 0.9
        provider = _mock_provider('{"score": 0.8, "passed": true, "feedback": "Close."}')
        ev = FillBlankEvaluator(provider)
        r = ev.evaluate("blue-ish", fill_blank_exercise)
        # score 0.8 < threshold 0.9 → should not pass
        assert r.passed is False


# ── WriteupEvaluator ───────────────────────────────────────────────────────────


class TestWriteupEvaluator:
    def test_too_short_fails_immediately(self, writeup_exercise):
        writeup_exercise.rubric.min_words = 50
        provider = _mock_provider("{}")
        ev = WriteupEvaluator(provider)
        r = ev.evaluate("Too short.", writeup_exercise)
        assert r.passed is False
        assert "short" in r.feedback.lower()

    def test_passes_on_good_ai_response(self, writeup_exercise):
        response = """{
            "overall_score": 0.85,
            "passed": true,
            "feedback": "Good answer.",
            "dimension_scores": [
                {"name": "correctness", "score": 0.9, "feedback": "Accurate."},
                {"name": "depth", "score": 0.8, "feedback": "Thorough."},
                {"name": "clarity", "score": 0.85, "feedback": "Clear."}
            ]
        }"""
        ev = WriteupEvaluator(_mock_provider(response))
        r = ev.evaluate("Overfitting occurs when a model memorizes training data.", writeup_exercise)
        assert r.passed is True
        assert len(r.dimension_scores) == 3

    def test_broken_json_degrades_gracefully(self, writeup_exercise):
        ev = WriteupEvaluator(_mock_provider("not json"))
        r = ev.evaluate("Some valid length response here.", writeup_exercise)
        assert r.passed is False


# ── CodeEvaluator (integration-style, runs real pytest) ───────────────────────


class TestCodeEvaluator:
    def test_correct_solution(self, tmp_path: Path):
        """A correct binary search implementation should pass all tests."""
        test_file = tmp_path / "tests" / "test_bs.py"
        test_file.parent.mkdir()
        test_file.write_text(
            "from solution import add\n"
            "def test_add(): assert add(2, 3) == 5\n"
        )

        exercise_yaml = tmp_path / "ex.yaml"
        exercise_yaml.write_text("")  # not loaded; we build model directly

        exercise = CodeExercise(
            id="t004",
            type="code",
            title="Add two numbers",
            prompt="Implement add(a, b).",
            rubric={"test_file": "tests/test_bs.py", "timeout_seconds": 10},
        )

        ev = CodeEvaluator(exercise_dir=tmp_path)
        r = ev.evaluate("def add(a, b): return a + b", exercise)
        assert r.passed is True
        assert r.score == 1.0

    def test_failing_solution(self, tmp_path: Path):
        test_file = tmp_path / "tests" / "test_bs.py"
        test_file.parent.mkdir()
        test_file.write_text(
            "from solution import add\n"
            "def test_add(): assert add(2, 3) == 5\n"
        )
        exercise = CodeExercise(
            id="t004",
            type="code",
            title="Add",
            prompt="Implement add.",
            rubric={"test_file": "tests/test_bs.py"},
        )
        ev = CodeEvaluator(exercise_dir=tmp_path)
        r = ev.evaluate("def add(a, b): return 0", exercise)
        assert r.passed is False
        assert r.score < 1.0

    def test_syntax_error_in_solution(self, tmp_path: Path):
        test_file = tmp_path / "tests" / "test_bs.py"
        test_file.parent.mkdir()
        test_file.write_text(
            "from solution import add\n"
            "def test_add(): assert add(2, 3) == 5\n"
        )
        exercise = CodeExercise(
            id="t004",
            type="code",
            title="Add",
            prompt="Implement add.",
            rubric={"test_file": "tests/test_bs.py"},
        )
        ev = CodeEvaluator(exercise_dir=tmp_path)
        r = ev.evaluate("def add(a, b) return a + b  # syntax error", exercise)
        assert r.passed is False

    def test_missing_test_file(self, tmp_path: Path):
        exercise = CodeExercise(
            id="t004",
            type="code",
            title="Add",
            prompt="x",
            rubric={"test_file": "tests/nonexistent.py"},
        )
        ev = CodeEvaluator(exercise_dir=tmp_path)
        r = ev.evaluate("def add(a, b): return a + b", exercise)
        assert r.passed is False
        assert "not found" in r.feedback
