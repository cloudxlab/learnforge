"""Code evaluator — correctness is determined by pytest, never by AI.

AI is used *only* to explain failures in plain English after tests have
already determined pass/fail. This is a deliberate design invariant:
deterministic tests own the grade; AI owns the explanation.
"""
from __future__ import annotations

import logging
from pathlib import Path

from learnforge.evaluators.base import Evaluator
from learnforge.models.exercise import CodeExercise
from learnforge.providers.base import AIProvider
from learnforge.runners.code_runner import CodeRunner, TestRunResult
from learnforge.schemas.evaluation import EvaluationResult

logger = logging.getLogger(__name__)

_EXPLAIN_PROMPT = """\
A learner submitted code for this exercise:

Title: {title}
Prompt: {prompt}

Their code:
```python
{code}
```

Test failures:
{failures}

Explain what went wrong in 2-3 sentences using plain, encouraging language.
Do NOT give away the solution. Help them think, not copy."""


class CodeEvaluator(Evaluator):
    """Evaluates code exercises by running hidden pytest tests.

    Args:
        exercise_dir: Directory containing the exercise YAML. The rubric's
            test_file path is resolved relative to this directory.
        provider: Optional AI provider used to explain test failures.
        timeout: Seconds before the subprocess is killed.
    """

    def __init__(
        self,
        exercise_dir: Path,
        provider: AIProvider | None = None,
        timeout: int = 30,
    ) -> None:
        self._exercise_dir = exercise_dir
        self._provider = provider
        self._runner = CodeRunner(timeout=timeout)

    def evaluate(  # type: ignore[override]
        self,
        submission: str,
        exercise: CodeExercise,
        *,
        solution_file: Path | None = None,
    ) -> EvaluationResult:
        """Run tests and return a structured result.

        If *solution_file* is provided, the file is used directly (preserving
        the learner's filename so relative imports work). Otherwise *submission*
        text is written to solution.py.
        """
        rubric = exercise.rubric
        test_file = self._exercise_dir / rubric.test_file

        if not test_file.exists():
            return EvaluationResult(
                passed=False,
                score=0.0,
                feedback=f"Test file not found: {rubric.test_file}. This is a configuration error.",
            )

        if solution_file is not None:
            run_result = self._runner.run_from_file(solution_file, test_file)
        else:
            run_result = self._runner.run(submission, "solution.py", test_file)

        score = self._compute_score(run_result)
        passed = run_result.passed and score >= rubric.passing_threshold
        feedback = self._build_feedback(run_result, passed)

        # AI hint only when: there are failures, a provider is available,
        # and we have actual error text to explain.
        if not passed and self._provider and run_result.errors:
            hint = self._explain_failures(submission, exercise, run_result.errors)
            if hint:
                feedback = f"{feedback}\n\n[AI Hint] {hint}"

        return EvaluationResult(
            passed=passed,
            score=score,
            feedback=feedback,
            details={
                "total_tests": run_result.total,
                "passed_tests": run_result.total - run_result.failed,
                "failed_tests": run_result.failed,
                "returncode": run_result.returncode,
                "stdout": run_result.stdout[-3000:],
                "failures": run_result.errors[:10],
            },
        )

    # ── Private helpers ────────────────────────────────────────────────────

    def _compute_score(self, result: TestRunResult) -> float:
        if result.total == 0:
            return 0.0
        passing = result.total - result.failed
        return max(0.0, min(1.0, passing / result.total))

    def _build_feedback(self, result: TestRunResult, passed: bool) -> str:
        if passed:
            return f"All {result.total} test(s) passed."
        if result.total == 0:
            return "No tests ran. Verify your solution file is syntactically valid Python."
        lines = [f"{result.failed} of {result.total} test(s) failed:"]
        lines.extend(f"  • {self._clean_path(e)}" for e in result.errors[:5])
        if len(result.errors) > 5:
            lines.append(f"  … and {len(result.errors) - 5} more.")
        return "\n".join(lines)

    @staticmethod
    def _clean_path(line: str) -> str:
        """Strip learnforge temp dir paths so test names stay readable."""
        import re
        return re.sub(r"\S+/learnforge_\w+/", "", line)

    def _explain_failures(
        self, code: str, exercise: CodeExercise, errors: list[str]
    ) -> str:
        assert self._provider is not None
        try:
            prompt = _EXPLAIN_PROMPT.format(
                title=exercise.title,
                prompt=exercise.prompt,
                code=code[:3000],
                failures="\n".join(errors[:5]),
            )
            return self._provider.complete(prompt)
        except Exception as exc:
            logger.debug("AI explanation failed: %s", exc)
            return ""
