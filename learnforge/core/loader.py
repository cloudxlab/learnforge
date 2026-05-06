"""YAML exercise loader and file-system discovery.

Design notes:
- TypeAdapter is used instead of model_validate so the discriminated union
  (Exercise = MCQExercise | FillBlankExercise | ...) routes correctly.
- discover_exercises skips anything inside a 'tests/' path component so test
  helper YAML files (if any) are never confused with exercises.
"""
from __future__ import annotations

import logging
from pathlib import Path

import yaml
from pydantic import TypeAdapter, ValidationError

from learnforge.models.exercise import Exercise

logger = logging.getLogger(__name__)

_adapter: TypeAdapter[Exercise] = TypeAdapter(Exercise)


def load_exercise(path: Path) -> Exercise:
    """Load and validate a single exercise YAML file.

    Raises:
        FileNotFoundError: if the file does not exist.
        ValueError: if the YAML is malformed or fails schema validation.
    """
    if not path.exists():
        raise FileNotFoundError(f"Exercise file not found: {path}")

    raw = path.read_text(encoding="utf-8")

    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML parse error in {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError(f"Expected a YAML mapping in {path}, got {type(data).__name__}.")

    try:
        return _adapter.validate_python(data)
    except ValidationError as exc:
        raise ValueError(f"Schema validation failed for {path}:\n{exc}") from exc


def discover_exercises(root: Path) -> list[tuple[Path, Exercise]]:
    """Recursively find all exercise YAML files under *root*.

    Skips any file whose path contains a 'tests' component (those are pytest
    files, not exercise definitions).

    Returns a list of (path, exercise) pairs, sorted by path.
    """
    results: list[tuple[Path, Exercise]] = []

    for yaml_file in sorted(root.rglob("*.yaml")):
        if "tests" in yaml_file.parts:
            continue
        try:
            exercise = load_exercise(yaml_file)
            results.append((yaml_file, exercise))
        except Exception as exc:
            logger.warning("Skipping %s — %s", yaml_file, exc)

    return results
