"""Evaluation result schemas — shared by all evaluator implementations."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DimensionScore(BaseModel):
    """Score for a single rubric dimension (e.g. correctness, clarity)."""

    name: str
    score: float = Field(ge=0.0, le=1.0)
    feedback: str


class EvaluationResult(BaseModel):
    """Structured output returned by every evaluator."""

    passed: bool
    score: float = Field(ge=0.0, le=1.0, description="Overall score, 0.0–1.0.")
    feedback: str = Field(description="Human-readable summary of the result.")
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Evaluator-specific extras (test counts, stdout, etc.).",
    )
    dimension_scores: list[DimensionScore] = Field(
        default_factory=list,
        description="Per-dimension breakdown (writeup exercises).",
    )
