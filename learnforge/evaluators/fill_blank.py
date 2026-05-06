"""Fill-in-the-blank evaluator using AI semantic evaluation.

Design:
- First fast-path: if semantic_check is disabled, do a plain keyword match.
- Main path: ask the AI to score 0.0–1.0 and return structured JSON.
- We ask for JSON explicitly and parse it; on failure we degrade gracefully
  instead of crashing, since LLM output is not 100% reliable.
"""
from __future__ import annotations

import json
import logging

from learnforge.evaluators.base import Evaluator
from learnforge.models.exercise import FillBlankExercise
from learnforge.providers.base import AIProvider
from learnforge.schemas.evaluation import EvaluationResult

logger = logging.getLogger(__name__)

_SYSTEM = (
    "You are a precise educational assessment system. "
    "Evaluate whether the learner's answer is semantically equivalent to an acceptable answer. "
    "Respond with valid JSON only — no markdown, no prose."
)

_PROMPT = """\
Exercise prompt: {prompt}

Acceptable concepts / phrasings: {patterns}

Learner's answer: "{answer}"

Is the learner's answer semantically correct or equivalent to any of the acceptable concepts?
Consider synonyms, alternative phrasings, and conceptually equivalent terms.

Respond with exactly this JSON structure (no other text):
{{
  "score": <float 0.0-1.0>,
  "passed": <boolean>,
  "feedback": "<one or two sentence explanation for the learner>"
}}"""


class FillBlankEvaluator(Evaluator):
    """Evaluates fill-in-the-blank answers via AI semantic comparison."""

    def __init__(self, provider: AIProvider) -> None:
        self._provider = provider

    def evaluate(self, submission: str, exercise: FillBlankExercise) -> EvaluationResult:  # type: ignore[override]
        rubric = exercise.rubric

        # Fast path: pure keyword matching when semantic_check is off.
        if not rubric.semantic_check:
            matched = any(
                pat.lower() in submission.lower() for pat in rubric.acceptable_patterns
            )
            return EvaluationResult(
                passed=matched,
                score=1.0 if matched else 0.0,
                feedback="Matched expected pattern." if matched else "No matching pattern found.",
            )

        patterns_str = (
            ", ".join(f'"{p}"' for p in rubric.acceptable_patterns)
            if rubric.acceptable_patterns
            else "any reasonable, correct answer"
        )
        prompt = _PROMPT.format(
            prompt=exercise.prompt,
            patterns=patterns_str,
            answer=submission.strip(),
        )

        try:
            raw = self._provider.complete(prompt, system=_SYSTEM)
            data = json.loads(raw.strip())
            score = float(data["score"])
            passed = score >= rubric.passing_threshold
            return EvaluationResult(
                passed=passed,
                score=score,
                feedback=data.get("feedback", ""),
            )
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
            logger.warning("AI evaluation parse error: %s — raw: %.200s", exc, raw if "raw" in dir() else "")
            return EvaluationResult(
                passed=False,
                score=0.0,
                feedback="Could not parse AI evaluation. Please try again.",
            )
