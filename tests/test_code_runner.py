"""Tests for the CodeRunner subprocess isolation layer."""
from __future__ import annotations

from pathlib import Path

import pytest

from learnforge.runners.code_runner import CodeRunner


@pytest.fixture()
def runner() -> CodeRunner:
    return CodeRunner(timeout=10)


def _make_test_file(tmp_path: Path, content: str) -> Path:
    tf = tmp_path / "test_runner_suite.py"
    tf.write_text(content, encoding="utf-8")
    return tf


class TestCodeRunnerRun:
    def test_passing_solution(self, tmp_path, runner):
        test_file = _make_test_file(
            tmp_path,
            "from solution import greet\ndef test_greet(): assert greet('World') == 'Hello, World!'\n",
        )
        solution = "def greet(name): return f'Hello, {name}!'"
        result = runner.run(solution, "solution.py", test_file)
        assert result.passed is True
        assert result.total >= 1
        assert result.failed == 0

    def test_failing_solution(self, tmp_path, runner):
        test_file = _make_test_file(
            tmp_path,
            "from solution import greet\ndef test_greet(): assert greet('World') == 'Hello, World!'\n",
        )
        solution = "def greet(name): return 'wrong'"
        result = runner.run(solution, "solution.py", test_file)
        assert result.passed is False
        assert result.failed >= 1

    def test_syntax_error_fails(self, tmp_path, runner):
        test_file = _make_test_file(
            tmp_path,
            "from solution import greet\ndef test_greet(): assert greet() == 'x'\n",
        )
        solution = "def greet(: pass"  # deliberate syntax error
        result = runner.run(solution, "solution.py", test_file)
        assert result.passed is False

    def test_run_from_file(self, tmp_path, runner):
        test_file = _make_test_file(
            tmp_path,
            "from solution import val\ndef test_val(): assert val() == 42\n",
        )
        sol_file = tmp_path / "solution.py"
        sol_file.write_text("def val(): return 42", encoding="utf-8")
        result = runner.run_from_file(sol_file, test_file)
        assert result.passed is True
