"""Writeup evaluator — scores long-form responses along multiple rubric dimensions.

The AI returns a structured JSON object with per-dimension scores plus an
overall score. This gives learners actionable, dimension-specific feedback
rather than a single opaque number.
"""
from __future__ import annotations

import json
import logging

from learnforge.evaluators.base import Evaluator
from learnforge.models.exercise import WriteupExercise
from learnforge.providers.base import AIProvider
from learnforge.schemas.evaluation import DimensionScore, EvaluationResult

logger = logging.getLogger(__name__)

_SYSTEM = (
    "You are a rigorous but fair educational assessment system. "
    "Score learner responses using the provided rubric. "
    "Respond with valid JSON only — no markdown fences, no prose outside the JSON."
)

_PROMPT = """\
Exercise title: {title}
Exercise prompt: {prompt}

Required concepts (must be addressed for full credit): {must_include}
Scoring dimensions: {dimensions}

Learner's response:
---
{answer}
---

Score each dimension from 0.0 (absent/wrong) to 1.0 (excellent).
Compute overall_score as the mean of dimension scores.
Set passed to true if overall_score >= {threshold}.

Respond with exactly this JSON (no other text):
{{
  "overall_score": <float 0.0-1.0>,
  "passed": <boolean>,
  "feedback": "<2-3 sentences of overall feedback for the learner>",
  "dimension_scores": [
    {{"name": "<dimension>", "score": <float 0.0-1.0>, "feedback": "<one sentence>"}},
    ...one entry per dimension...
  ]
}}"""


class WriteupEvaluator(Evaluator):
    """Evaluates writeup responses using AI rubric scoring."""

    def __init__(self, provider: AIProvider) -> None:
        self._provider = provider

    def evaluate(self, submission: str, exercise: WriteupExercise) -> EvaluationResult:  # type: ignore[override]
        rubric = exercise.rubric
        word_count = len(submission.split())

        if word_count < rubric.min_words:
            return EvaluationResult(
                passed=False,
                score=0.0,
                feedback=(
                    f"Response is too short ({word_count} words). "
                    f"Please write at least {rubric.min_words} words."
                ),
            )

        prompt = _PROMPT.format(
            title=exercise.title,
            prompt=exercise.prompt,
            must_include=(
                ", ".join(f'"{c}"' for c in rubric.must_include)
                if rubric.must_include
                else "none specified"
            ),
            dimensions=", ".join(rubric.scoring_dimensions),
            answer=submission.strip(),
            threshold=rubric.passing_threshold,
        )

        try:
            raw = self._provider.complete(prompt, system=_SYSTEM)
            data = json.loads(raw.strip())
            score = float(data["overall_score"])
            passed = score >= rubric.passing_threshold

            dimension_scores = [
                DimensionScore(
                    name=d["name"],
                    score=float(d["score"]),
                    feedback=d.get("feedback", ""),
                )
                for d in data.get("dimension_scores", [])
            ]

            return EvaluationResult(
                passed=passed,
                score=score,
                feedback=data.get("feedback", ""),
                dimension_scores=dimension_scores,
            )
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
            logger.warning("Writeup evaluation parse error: %s", exc)
            return EvaluationResult(
                passed=False,
                score=0.0,
                feedback="Could not parse AI evaluation. Please try again.",
            )
