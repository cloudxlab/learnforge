"""MCQ evaluator — deterministic exact-match, no AI required."""
from __future__ import annotations

from learnforge.evaluators.base import Evaluator
from learnforge.models.exercise import MCQExercise
from learnforge.schemas.evaluation import EvaluationResult


class MCQEvaluator(Evaluator):
    """Evaluates MCQ exercises by case-insensitive letter comparison."""

    def evaluate(self, submission: str, exercise: MCQExercise) -> EvaluationResult:  # type: ignore[override]
        given = submission.strip().upper()
        correct = exercise.answer.strip().upper()
        passed = given == correct

        if passed:
            option_text = exercise.options.get(correct, "")
            feedback = f"Correct! {correct}. {option_text}"
        else:
            correct_text = exercise.options.get(correct, "")
            given_text = exercise.options.get(given, "unknown option")
            feedback = (
                f"Incorrect. You chose {given} ({given_text}). "
                f"The correct answer is {correct} — {correct_text}."
            )

        return EvaluationResult(
            passed=passed,
            score=1.0 if passed else 0.0,
            feedback=feedback,
        )
