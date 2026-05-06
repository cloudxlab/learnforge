"""Isolated code runner for code exercises.

Architecture:
- Learner code and the test file are copied into a fresh tempdir for each run.
- pytest is invoked via subprocess (not eval/exec) for isolation.
- stdout/stderr are captured and parsed; the raw output is preserved for
  display and for the optional AI explanation step.
- Timeout prevents infinite loops from hanging the CLI.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Pattern: "3 passed, 1 failed in 0.12s"
_SUMMARY_RE = re.compile(
    r"(?:(\d+)\s+passed)?[,\s]*(?:(\d+)\s+failed)?[,\s]*(?:(\d+)\s+error(?:s)?)?",
    re.IGNORECASE,
)


class TestRunResult(BaseModel):
    """Structured outcome of a pytest run."""

    passed: bool
    total: int = 0
    failed: int = 0
    errors: list[str] = []
    stdout: str = ""
    stderr: str = ""
    returncode: int = 0


class CodeRunner:
    """Runs pytest against learner code in an isolated temporary directory."""

    def __init__(self, timeout: int = 30) -> None:
        self._timeout = timeout

    # ── Public API ─────────────────────────────────────────────────────────

    def run(
        self,
        solution_code: str,
        solution_filename: str,
        test_file_path: Path,
    ) -> TestRunResult:
        """Write solution code to a tempdir and run the test file against it."""
        with tempfile.TemporaryDirectory(prefix="learnforge_") as tmp:
            tmp_path = Path(tmp)
            (tmp_path / solution_filename).write_text(solution_code, encoding="utf-8")
            shutil.copy2(test_file_path, tmp_path / test_file_path.name)
            return self._run_pytest(tmp_path, tmp_path / test_file_path.name)

    def run_from_file(
        self,
        solution_file: Path,
        test_file_path: Path,
    ) -> TestRunResult:
        """Read solution from disk and run tests against it.

        The solution is always written as 'solution.py' in the temp dir so
        that test files can reliably do `from solution import ...` regardless
        of what the learner named their file.
        """
        code = solution_file.read_text(encoding="utf-8")
        return self.run(code, "solution.py", test_file_path)

    # ── Private helpers ────────────────────────────────────────────────────

    def _run_pytest(self, working_dir: Path, test_file: Path) -> TestRunResult:
        cmd = [
            sys.executable,
            "-m",
            "pytest",
            str(test_file),
            "-v",
            "--tb=short",
            "--no-header",
            "-p",
            "no:cacheprovider",
        ]
        logger.debug("Running: %s  (cwd=%s)", " ".join(cmd), working_dir)

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=working_dir,
                timeout=self._timeout,
            )
        except subprocess.TimeoutExpired:
            logger.warning("Code execution timed out after %ds", self._timeout)
            return TestRunResult(
                passed=False,
                errors=[f"Execution timed out after {self._timeout}s. Check for infinite loops."],
            )
        except FileNotFoundError as exc:
            return TestRunResult(
                passed=False,
                errors=[f"Could not run pytest: {exc}"],
            )

        return self._parse(proc)

    def _parse(self, proc: subprocess.CompletedProcess) -> TestRunResult:
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        passed_count = failed_count = error_count = 0
        failure_lines: list[str] = []

        for line in stdout.splitlines():
            # Capture individual FAILED / ERROR lines for display.
            if line.startswith("FAILED ") or line.startswith("ERROR "):
                failure_lines.append(line.strip())

            # Parse the final summary line.
            # Examples: "3 passed", "2 passed, 1 failed", "1 error"
            if re.search(r"\d+\s+(passed|failed|error)", line, re.IGNORECASE):
                for m in _SUMMARY_RE.finditer(line):
                    if m.group(1):
                        passed_count += int(m.group(1))
                    if m.group(2):
                        failed_count += int(m.group(2))
                    if m.group(3):
                        error_count += int(m.group(3))

        total = passed_count + failed_count + error_count
        actually_passed = proc.returncode == 0

        return TestRunResult(
            passed=actually_passed,
            total=total,
            failed=failed_count + error_count,
            errors=failure_lines,
            stdout=stdout,
            stderr=stderr,
            returncode=proc.returncode,
        )
