"""Tests for the YAML exercise loader."""
from __future__ import annotations

from pathlib import Path

import pytest

from learnforge.core.loader import discover_exercises, load_exercise
from learnforge.models.exercise import ExerciseType, MCQExercise


def _write_yaml(tmp_path: Path, name: str, content: str) -> Path:
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


MCQ_YAML = """\
id: t001
type: mcq
title: Test
prompt: What is X?
options:
  A: "Yes"
  B: "No"
answer: A
"""

INVALID_YAML = "key: [unclosed"

MISSING_FIELD_YAML = """\
id: t002
type: mcq
title: Missing fields
prompt: What?
options:
  A: "something"
# answer is missing
"""


class TestLoadExercise:
    def test_valid_mcq(self, tmp_path):
        path = _write_yaml(tmp_path, "ex.yaml", MCQ_YAML)
        ex = load_exercise(path)
        assert isinstance(ex, MCQExercise)
        assert ex.id == "t001"
        assert ex.type == ExerciseType.MCQ

    def test_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_exercise(tmp_path / "ghost.yaml")

    def test_invalid_yaml_syntax(self, tmp_path):
        path = _write_yaml(tmp_path, "bad.yaml", INVALID_YAML)
        with pytest.raises(ValueError, match="YAML parse error"):
            load_exercise(path)

    def test_missing_required_field(self, tmp_path):
        path = _write_yaml(tmp_path, "missing.yaml", MISSING_FIELD_YAML)
        with pytest.raises(ValueError, match="Schema validation failed"):
            load_exercise(path)

    def test_non_mapping_yaml(self, tmp_path):
        path = _write_yaml(tmp_path, "list.yaml", "- item1\n- item2\n")
        with pytest.raises(ValueError, match="Expected a YAML mapping"):
            load_exercise(path)


class TestDiscoverExercises:
    def test_finds_yaml_files(self, tmp_path):
        subdir = tmp_path / "topic"
        subdir.mkdir()
        _write_yaml(subdir, "001_mcq.yaml", MCQ_YAML)
        results = discover_exercises(tmp_path)
        assert len(results) == 1
        assert results[0][1].id == "t001"

    def test_skips_test_directories(self, tmp_path):
        subdir = tmp_path / "topic" / "tests"
        subdir.mkdir(parents=True)
        _write_yaml(subdir, "test_helper.yaml", MCQ_YAML)
        results = discover_exercises(tmp_path)
        assert len(results) == 0

    def test_skips_invalid_gracefully(self, tmp_path):
        _write_yaml(tmp_path, "good.yaml", MCQ_YAML)
        _write_yaml(tmp_path, "bad.yaml", MISSING_FIELD_YAML)
        results = discover_exercises(tmp_path)
        assert len(results) == 1

    def test_empty_directory(self, tmp_path):
        results = discover_exercises(tmp_path)
        assert results == []
