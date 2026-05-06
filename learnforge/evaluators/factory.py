"""Evaluator factory — maps ExerciseType to the right Evaluator subclass."""
from __future__ import annotations

from pathlib import Path

from learnforge.evaluators.base import Evaluator
from learnforge.evaluators.code import CodeEvaluator
from learnforge.evaluators.fill_blank import FillBlankEvaluator
from learnforge.evaluators.mcq import MCQEvaluator
from learnforge.evaluators.writeup import WriteupEvaluator
from learnforge.models.exercise import ExerciseType
from learnforge.providers.base import AIProvider


def get_evaluator(
    exercise_type: ExerciseType,
    *,
    provider: AIProvider | None = None,
    exercise_file: Path | None = None,
) -> Evaluator:
    """Return the correct evaluator for the given exercise type.

    Args:
        exercise_type: Which type of exercise to evaluate.
        provider: AI provider instance (required for fill_blank, writeup; optional for code).
        exercise_file: Path to the exercise YAML (required for code — test file is resolved
            relative to its parent directory).

    Raises:
        ValueError: If a required argument is missing for the chosen type.
    """
    if exercise_type == ExerciseType.MCQ:
        return MCQEvaluator()

    if exercise_type == ExerciseType.FILL_BLANK:
        if provider is None:
            raise ValueError("FillBlankEvaluator requires an AI provider.")
        return FillBlankEvaluator(provider)

    if exercise_type == ExerciseType.WRITEUP:
        if provider is None:
            raise ValueError("WriteupEvaluator requires an AI provider.")
        return WriteupEvaluator(provider)

    if exercise_type == ExerciseType.CODE:
        exercise_dir = exercise_file.parent if exercise_file else Path(".")
        return CodeEvaluator(exercise_dir, provider)

    raise ValueError(f"Unknown exercise type: {exercise_type!r}")
