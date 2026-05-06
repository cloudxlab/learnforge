"""Exercise domain models — the core schema used by all evaluators and the CLI.

Every exercise shares a common base (id, type, title, difficulty, tags, prompt).
Each subtype adds its own rubric and optional fields.
Discriminated union lets pydantic route YAML dicts to the right class automatically.
"""
from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field


class ExerciseType(str, Enum):
    MCQ = "mcq"
    FILL_BLANK = "fill_blank"
    WRITEUP = "writeup"
    CODE = "code"


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


# ─── Rubric models ────────────────────────────────────────────────────────────


class FillBlankRubric(BaseModel):
    """Rubric for fill-in-the-blank exercises."""

    acceptable_patterns: list[str] = Field(
        default_factory=list,
        description="Keywords/phrases that constitute a correct answer.",
    )
    semantic_check: bool = Field(
        default=True,
        description="If True, use AI semantic evaluation instead of keyword match only.",
    )
    passing_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Minimum score (0–1) required to pass.",
    )


class WriteupRubric(BaseModel):
    """Rubric for long-form writeup exercises."""

    must_include: list[str] = Field(
        default_factory=list,
        description="Concepts the response must address to be considered correct.",
    )
    scoring_dimensions: list[str] = Field(
        default=["correctness", "depth", "clarity"],
        description="Dimensions the AI evaluates independently.",
    )
    min_words: int = Field(
        default=20,
        ge=1,
        description="Minimum word count before AI evaluation runs.",
    )
    passing_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
    )


class CodeRubric(BaseModel):
    """Rubric for code exercises."""

    test_file: str = Field(
        description=(
            "Path to the pytest file, relative to the directory containing the exercise YAML. "
            "Example: 'tests/test_004_binary_search.py'"
        )
    )
    timeout_seconds: int = Field(default=30, ge=1)
    language: str = Field(default="python")
    passing_threshold: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Fraction of tests that must pass (1.0 = all).",
    )


# ─── Exercise models ──────────────────────────────────────────────────────────


class BaseExercise(BaseModel):
    """Fields common to every exercise type."""

    id: str
    type: ExerciseType
    title: str
    difficulty: Difficulty = Difficulty.BEGINNER
    concept_tags: list[str] = Field(default_factory=list)
    prompt: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class MCQExercise(BaseExercise):
    """Multiple-choice question with a single correct answer."""

    type: Literal[ExerciseType.MCQ] = ExerciseType.MCQ
    options: dict[str, str] = Field(description="Mapping of letter → option text.")
    answer: str = Field(description="The correct option letter (e.g. 'B').")


class FillBlankExercise(BaseExercise):
    """Fill-in-the-blank exercise evaluated semantically by an AI provider."""

    type: Literal[ExerciseType.FILL_BLANK] = ExerciseType.FILL_BLANK
    rubric: FillBlankRubric = Field(default_factory=FillBlankRubric)


class WriteupExercise(BaseExercise):
    """Long-form explanation evaluated by an AI provider against a rubric."""

    type: Literal[ExerciseType.WRITEUP] = ExerciseType.WRITEUP
    rubric: WriteupRubric = Field(default_factory=WriteupRubric)


class CodeExercise(BaseExercise):
    """Coding exercise where correctness is decided by pytest, not by AI."""

    type: Literal[ExerciseType.CODE] = ExerciseType.CODE
    starter_code: str | None = Field(
        default=None,
        description="Scaffold shown to the learner before they start coding.",
    )
    rubric: CodeRubric
    solution: str | None = Field(
        default=None,
        description="Reference solution — kept hidden from the learner.",
    )


# Discriminated union — pydantic routes on the 'type' field automatically.
Exercise = Annotated[
    Union[MCQExercise, FillBlankExercise, WriteupExercise, CodeExercise],
    Field(discriminator="type"),
]
