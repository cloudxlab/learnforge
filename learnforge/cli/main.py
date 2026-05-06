"""LearnForge CLI — entry point for all user-facing commands.

Commands:
  learnforge run <exercise.yaml>            — run a single exercise
  learnforge test <exercise.yaml> <sol.py>  — code-only: test a solution file
  learnforge start [--dir exercises/]       — run all exercises sequentially
"""
from __future__ import annotations

import sys
from itertools import groupby
from pathlib import Path

import typer
from rich.prompt import Prompt

from learnforge.cli.display import (
    console,
    display_error,
    display_exercise,
    display_info,
    display_progress_banner,
    display_result,
    display_session_summary,
    display_starter_code,
)
from learnforge.core.loader import discover_exercises, load_exercise
from learnforge.core.session import ExerciseAttempt, Session, save_session
from learnforge.evaluators.factory import get_evaluator
from learnforge.models.exercise import (
    CodeExercise,
    ExerciseType,
    FillBlankExercise,
    MCQExercise,
    WriteupExercise,
)
from learnforge.providers.factory import get_provider
from learnforge.schemas.evaluation import EvaluationResult
from learnforge.utils.config import get_settings
from learnforge.utils.logging import configure_logging

app = typer.Typer(
    name="learnforge",
    help="Open-source AI-native exercise engine. Learn by invention.",
    add_completion=False,
    rich_markup_mode="rich",
)


# ── Shared helpers ─────────────────────────────────────────────────────────────


def _load_or_exit(path: Path):
    try:
        return load_exercise(path)
    except (FileNotFoundError, ValueError) as exc:
        display_error(str(exc))
        raise typer.Exit(1)


def _get_provider_optional():
    try:
        return get_provider()
    except RuntimeError:
        display_info(
            "No AI provider configured — AI-based hints are disabled. "
            "See .env.example to set up a provider."
        )
        return None


def _get_provider_or_exit():
    try:
        return get_provider()
    except RuntimeError as exc:
        display_error(str(exc))
        raise typer.Exit(1)


def _flush_stdin() -> None:
    """Discard buffered keystrokes so leftover Enter presses don't fire the next prompt."""
    try:
        import termios
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except Exception:
        pass  # non-TTY (piped input, CI, tests) — silently skip


def _topic_path(ex_path: Path, exercises_dir: Path) -> str:
    """Return a ' / '-separated breadcrumb for the exercise's containing folder.

    exercises/DeepLearning/Training/Sequential/001.yaml, root=exercises
    → 'DeepLearning / Training / Sequential'
    """
    try:
        rel = ex_path.parent.relative_to(exercises_dir)
        return " / ".join(rel.parts) if rel.parts else ""
    except ValueError:
        return ""


def _collect_multiline(prompt_text: str = "Enter your response") -> str:
    """Collect multi-line input; two consecutive blank lines = done."""
    console.print(f"\n[dim]{prompt_text} (press Enter twice to finish):[/]\n")
    lines: list[str] = []
    blank_streak = 0
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            blank_streak += 1
            if blank_streak >= 2 and lines:
                break
            lines.append(line)
        else:
            blank_streak = 0
            lines.append(line)
    return "\n".join(lines).strip()


# ── Core exercise runner ───────────────────────────────────────────────────────


def _run_exercise(
    exercise_path: Path,
    solution: Path | None = None,
) -> tuple[str, EvaluationResult] | None:
    """Run one exercise interactively. Returns (submission, result) or None on error."""
    exercise = _load_or_exit(exercise_path)
    display_exercise(exercise)

    if exercise.type == ExerciseType.MCQ:
        assert isinstance(exercise, MCQExercise)
        submission = Prompt.ask("\nYour answer").strip()
        result = get_evaluator(ExerciseType.MCQ).evaluate(submission, exercise)

    elif exercise.type == ExerciseType.FILL_BLANK:
        assert isinstance(exercise, FillBlankExercise)
        submission = Prompt.ask("\nFill in the blank").strip()
        provider = _get_provider_or_exit()
        with console.status("[dim]Evaluating with AI…[/]", spinner="dots"):
            result = get_evaluator(ExerciseType.FILL_BLANK, provider=provider).evaluate(
                submission, exercise
            )

    elif exercise.type == ExerciseType.WRITEUP:
        assert isinstance(exercise, WriteupExercise)
        submission = _collect_multiline("Write your explanation")
        if not submission:
            display_error("Empty response — skipping this exercise.")
            return None
        console.print("[dim]✓ Submission received — evaluating…[/]")
        provider = _get_provider_or_exit()
        with console.status("[dim]Evaluating with AI…[/]", spinner="dots"):
            result = get_evaluator(ExerciseType.WRITEUP, provider=provider).evaluate(
                submission, exercise
            )

    elif exercise.type == ExerciseType.CODE:
        assert isinstance(exercise, CodeExercise)
        if exercise.starter_code:
            display_starter_code(exercise.starter_code)

        if solution is None:
            solution_str = Prompt.ask("\nPath to your solution file").strip()
            solution = Path(solution_str)

        if not solution.exists():
            display_error(f"Solution file not found: {solution} — skipping.")
            return None

        provider = _get_provider_optional()
        evaluator = get_evaluator(
            ExerciseType.CODE, provider=provider, exercise_file=exercise_path
        )
        submission = solution.read_text(encoding="utf-8")
        result = evaluator.evaluate(submission, exercise, solution_file=solution)  # type: ignore[call-arg]

    else:
        display_error(f"Unsupported exercise type: {exercise.type}")
        return None

    console.print()
    display_result(result)
    return submission, result


# ── Commands ───────────────────────────────────────────────────────────────────


@app.callback()
def _global(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
) -> None:
    """LearnForge: open-source AI-native exercise engine."""
    settings = get_settings()
    configure_logging("DEBUG" if verbose else settings.log_level)


@app.command()
def run(
    exercise_path: Path = typer.Argument(..., help="Path to the exercise YAML file."),
    solution: Path | None = typer.Option(
        None, "--solution", "-s", help="Solution file path (code exercises)."
    ),
) -> None:
    """Run a single exercise interactively."""
    outcome = _run_exercise(exercise_path, solution)
    if outcome is None or not outcome[1].passed:
        raise typer.Exit(1)


@app.command()
def test(
    exercise_path: Path = typer.Argument(..., help="Path to the code exercise YAML."),
    solution: Path | None = typer.Argument(
        None, help="Path to your solution file. Prompted if omitted."
    ),
) -> None:
    """Test a code solution against hidden test cases.

    Example:
        learnforge test exercises/machine_learning/004_code.yaml my_solution.py
    """
    exercise = _load_or_exit(exercise_path)

    if exercise.type != ExerciseType.CODE:
        display_error(
            f"'{exercise.id}' is a {exercise.type.value} exercise. "
            "Use 'learnforge run' for non-code exercises."
        )
        raise typer.Exit(1)

    assert isinstance(exercise, CodeExercise)
    display_exercise(exercise)

    if exercise.starter_code:
        display_starter_code(exercise.starter_code)

    if solution is None:
        solution_str = Prompt.ask("\nPath to your solution file").strip()
        solution = Path(solution_str)

    if not solution.exists():
        display_error(f"Solution file not found: {solution}")
        raise typer.Exit(1)

    display_info(f"Running tests against: {solution}")

    provider = _get_provider_optional()
    evaluator = get_evaluator(
        ExerciseType.CODE, provider=provider, exercise_file=exercise_path
    )
    submission = solution.read_text(encoding="utf-8")
    result = evaluator.evaluate(submission, exercise, solution_file=solution)  # type: ignore[call-arg]

    console.print()
    display_result(result)

    if not result.passed:
        raise typer.Exit(1)


@app.command()
def start(
    exercises_dir: Path = typer.Option(
        Path("exercises"),
        "--dir",
        "-d",
        help="Root directory to search for exercises.",
    ),
) -> None:
    """Run all exercises sequentially, saving scores as you go.

    After each exercise the result is recorded and you are automatically
    advanced to the next one. A full score summary is shown at the end.

    Example:
        learnforge start
        learnforge start --dir exercises/machine_learning
    """
    discovered = discover_exercises(exercises_dir)

    if not discovered:
        display_error(f"No exercises found under: {exercises_dir}")
        raise typer.Exit(1)

    total_exercises = len(discovered)
    console.print(
        f"\n[bold]LearnForge[/]  —  {total_exercises} exercise(s) found"
    )

    # Group by folder path so the list shows a navigable hierarchy.
    _diff_color = {"beginner": "green", "intermediate": "yellow", "advanced": "red"}
    global_idx = 0
    for topic, group_iter in groupby(discovered, key=lambda item: _topic_path(item[0], exercises_dir)):
        items = list(group_iter)
        header = topic or "General"
        console.print(f"\n  [bold]{header}[/]")
        console.print(f"  [dim]{'─' * len(header)}[/]")
        for path, ex in items:
            global_idx += 1
            diff_color = _diff_color.get(ex.difficulty.value, "white")
            console.print(
                f"    [dim]{global_idx:>3}.[/]  "
                f"[{diff_color}]{ex.type.value:<12}[/]  "
                f"[bold]{ex.title}[/]"
            )

    console.print()
    choice = Prompt.ask(
        f"Start from exercise number (1–{total_exercises}), or 'q' to quit",
        default="1",
    ).strip()

    if choice.lower() in {"q", "quit", "exit"}:
        raise typer.Exit(0)

    try:
        start_idx = int(choice) - 1
        if not (0 <= start_idx < total_exercises):
            raise ValueError
    except ValueError:
        display_error(f"Invalid selection: {choice!r}")
        raise typer.Exit(1)

    # ── Session setup ──────────────────────────────────────────────────────

    session = Session(exercises_dir=str(exercises_dir))
    session_path: Path | None = None

    exercises_to_run = discovered[start_idx:]
    run_count = len(exercises_to_run)

    # ── Main loop ──────────────────────────────────────────────────────────

    try:
        for seq, (ex_path, _) in enumerate(exercises_to_run, 1):
            overall_num = start_idx + seq  # position in the full list
            topic = _topic_path(ex_path, exercises_dir)
            topic_str = f"  [dim]{topic}[/]" if topic else ""
            console.print(
                f"\n[bold dim]─── Exercise {overall_num} of {total_exercises} "
                f"({'last' if seq == run_count else f'{run_count - seq} remaining'})"
                f"{topic_str} ───[/bold dim]\n"
            )

            outcome: tuple[str, EvaluationResult] | None = None
            while True:
                outcome = _run_exercise(ex_path)

                if outcome is None:
                    break  # error or skip — no retry

                _, result = outcome
                if result.passed:
                    break  # correct — advance

                # Failed — offer a retry before recording the attempt.
                _flush_stdin()
                retry = Prompt.ask(
                    "\nRetry this exercise?",
                    choices=["y", "n"],
                    default="y",
                ).strip().lower()
                if retry != "y":
                    break
                console.print()  # visual gap before re-displaying the exercise

            if outcome is not None:
                submission_text, result = outcome

                # Reload exercise for metadata (already loaded inside _run_exercise,
                # but we need it here for the attempt record).
                try:
                    ex = load_exercise(ex_path)
                except Exception:
                    ex = None  # type: ignore[assignment]

                attempt = ExerciseAttempt(
                    exercise_id=ex.id if ex else str(ex_path.stem),
                    exercise_path=str(ex_path),
                    exercise_type=ex.type.value if ex else "unknown",
                    title=ex.title if ex else str(ex_path.stem),
                    topic=topic,
                    submission=submission_text[:500],
                    score=result.score,
                    passed=result.passed,
                    feedback=result.feedback[:300],
                )
                session.record(attempt)
                session_path = save_session(session)

            # Progress banner after every exercise.
            display_progress_banner(
                current=session.total,
                total=total_exercises,
                passed=session.passed_count,
                average_score=session.average_score,
            )

            # Prompt before advancing (except after the last exercise).
            if seq < run_count:
                _flush_stdin()  # discard any Enter presses buffered during evaluation
                cont = Prompt.ask(
                    "Press [bold]Enter[/] for the next exercise, or [bold]q[/] to stop",
                    default="",
                ).strip().lower()
                if cont in {"q", "quit", "exit"}:
                    console.print("[dim]Stopping early — showing results so far.[/]\n")
                    break

    except KeyboardInterrupt:
        console.print("\n[dim]Interrupted — showing results so far.[/]\n")

    # ── Final summary ──────────────────────────────────────────────────────

    if session.total == 0:
        display_info("No exercises were completed.")
        raise typer.Exit(0)

    display_session_summary(session)

    if session_path:
        console.print(f"[dim]Session saved → {session_path}[/]\n")

    if session.passed_count < session.total:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
