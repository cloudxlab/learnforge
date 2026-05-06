"""Abstract evaluator interface."""
from __future__ import annotations

from abc import ABC, abstractmethod

from learnforge.models.exercise import BaseExercise
from learnforge.schemas.evaluation import EvaluationResult


class Evaluator(ABC):
    """Base class for all exercise evaluators.

    Each concrete evaluator receives a submission (plain string) and the
    full exercise model, and returns a structured EvaluationResult.
    """

    @abstractmethod
    def evaluate(self, submission: str, exercise: BaseExercise) -> EvaluationResult:
        """Evaluate a learner's submission.

        Args:
            submission: The learner's raw answer as a string.
            exercise: The exercise being evaluated.

        Returns:
            A fully-populated EvaluationResult.
        """
        ...
