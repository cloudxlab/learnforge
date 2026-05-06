"""Tests for the _topic_path breadcrumb helper."""
from __future__ import annotations

from pathlib import Path

from learnforge.cli.main import _topic_path


class TestTopicPath:
    def test_single_level(self, tmp_path):
        root = tmp_path / "exercises"
        ex = root / "MachineLearning" / "001.yaml"
        assert _topic_path(ex, root) == "MachineLearning"

    def test_deep_nesting(self, tmp_path):
        root = tmp_path / "exercises"
        ex = root / "DeepLearning" / "Training" / "Sequential" / "TFKeras" / "001.yaml"
        assert _topic_path(ex, root) == "DeepLearning / Training / Sequential / TFKeras"

    def test_exercise_directly_in_root(self, tmp_path):
        root = tmp_path / "exercises"
        ex = root / "001.yaml"
        assert _topic_path(ex, root) == ""

    def test_outside_root_returns_empty(self, tmp_path):
        root = tmp_path / "exercises"
        ex = tmp_path / "other" / "001.yaml"
        assert _topic_path(ex, root) == ""

    def test_two_levels(self, tmp_path):
        root = tmp_path / "exercises"
        ex = root / "Subject" / "Chapter" / "001.yaml"
        assert _topic_path(ex, root) == "Subject / Chapter"
