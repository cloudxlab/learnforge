"""Tests for exercise schema validation."""
from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from learnforge.models.exercise import (
    CodeExercise,
    CodeRubric,
    Difficulty,
    Exercise,
    ExerciseType,
    FillBlankExercise,
    FillBlankRubric,
    MCQExercise,
    WriteupExercise,
    WriteupRubric,
)
from learnforge.schemas.evaluation import DimensionScore, EvaluationResult

_adapter: TypeAdapter[Exercise] = TypeAdapter(Exercise)


# ── MCQExercise ────────────────────────────────────────────────────────────────


class TestMCQExercise:
    _BASE = {
        "id": "test_001",
        "type": "mcq",
        "title": "Test MCQ",
        "prompt": "What is 2 + 2?",
        "options": {"A": "3", "B": "4", "C": "5"},
        "answer": "B",
    }

    def test_valid(self):
        ex = MCQExercise(**self._BASE)
        assert ex.id == "test_001"
        assert ex.type == ExerciseType.MCQ
        assert ex.answer == "B"
        assert ex.difficulty == Difficulty.BEGINNER

    def test_discriminated_union_routes_correctly(self):
        ex = _adapter.validate_python(self._BASE)
        assert isinstance(ex, MCQExercise)

    def test_missing_answer_raises(self):
        data = {**self._BASE}
        del data["answer"]
        with pytest.raises(ValidationError):
            MCQExercise(**data)

    def test_missing_options_raises(self):
        data = {**self._BASE}
        del data["options"]
        with pytest.raises(ValidationError):
            MCQExercise(**data)

    def test_defaults(self):
        ex = MCQExercise(**self._BASE)
        assert ex.concept_tags == []
        assert ex.metadata == {}


# ── FillBlankExercise ──────────────────────────────────────────────────────────


class TestFillBlankExercise:
    _BASE = {
        "id": "test_002",
        "type": "fill_blank",
        "title": "Fill blank",
        "prompt": "The sky is ______.",
    }

    def test_valid_no_rubric(self):
        ex = FillBlankExercise(**self._BASE)
        assert ex.rubric.passing_threshold == 0.7
        assert ex.rubric.semantic_check is True

    def test_rubric_overrides(self):
        ex = FillBlankExercise(
            **self._BASE,
            rubric={"acceptable_patterns": ["blue"], "passing_threshold": 0.9},
        )
        assert ex.rubric.acceptable_patterns == ["blue"]
        assert ex.rubric.passing_threshold == 0.9

    def test_discriminated_union_routes(self):
        ex = _adapter.validate_python(self._BASE)
        assert isinstance(ex, FillBlankExercise)


# ── WriteupExercise ────────────────────────────────────────────────────────────


class TestWriteupExercise:
    _BASE = {
        "id": "test_003",
        "type": "writeup",
        "title": "Explain something",
        "prompt": "Explain X in your own words.",
    }

    def test_valid(self):
        ex = WriteupExercise(**self._BASE)
        assert "correctness" in ex.rubric.scoring_dimensions
        assert ex.rubric.min_words == 20

    def test_rubric_must_include(self):
        ex = WriteupExercise(
            **self._BASE,
            rubric={"must_include": ["concept_a", "concept_b"]},
        )
        assert "concept_a" in ex.rubric.must_include


# ── CodeExercise ───────────────────────────────────────────────────────────────


class TestCodeExercise:
    _BASE = {
        "id": "test_004",
        "type": "code",
        "title": "Implement X",
        "prompt": "Implement X.",
        "rubric": {"test_file": "tests/test_x.py"},
    }

    def test_valid(self):
        ex = CodeExercise(**self._BASE)
        assert ex.rubric.test_file == "tests/test_x.py"
        assert ex.rubric.passing_threshold == 1.0
        assert ex.starter_code is None

    def test_with_starter_code(self):
        ex = CodeExercise(**self._BASE, starter_code="def x(): pass")
        assert ex.starter_code == "def x(): pass"

    def test_missing_test_file_raises(self):
        data = {**self._BASE, "rubric": {}}
        with pytest.raises(ValidationError):
            CodeExercise(**data)


# ── EvaluationResult ───────────────────────────────────────────────────────────


class TestEvaluationResult:
    def test_valid(self):
        r = EvaluationResult(passed=True, score=0.9, feedback="Great job.")
        assert r.passed is True
        assert r.dimension_scores == []

    def test_score_bounds(self):
        with pytest.raises(ValidationError):
            EvaluationResult(passed=True, score=1.5, feedback="x")

    def test_dimension_scores(self):
        r = EvaluationResult(
            passed=True,
            score=0.8,
            feedback="Good.",
            dimension_scores=[DimensionScore(name="clarity", score=0.8, feedback="Clear.")],
        )
        assert r.dimension_scores[0].name == "clarity"
