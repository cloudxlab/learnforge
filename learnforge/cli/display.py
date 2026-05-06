"""Rich display helpers — all terminal output flows through here.

Keeping display logic in one module means the rest of the codebase never
touches Rich directly, making it trivial to swap renderers or add tests.
"""
from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table

from learnforge.models.exercise import BaseExercise, MCQExercise
from learnforge.schemas.evaluation import EvaluationResult

console = Console()

_DIFFICULTY_COLOR = {
    "beginner": "green",
    "intermediate": "yellow",
    "advanced": "red",
}


def display_exercise(exercise: BaseExercise) -> None:
    """Render exercise header and prompt in a bordered panel."""
    diff_color = _DIFFICULTY_COLOR.get(exercise.difficulty.value, "white")
    tags = "  ".join(f"[cyan]#{t}[/]" for t in exercise.concept_tags)

    subtitle = (
        f"[{diff_color}]{exercise.difficulty.value.upper()}[/]"
        + (f"  {tags}" if tags else "")
    )

    body = exercise.prompt

    if isinstance(exercise, MCQExercise):
        body += "\n"
        for letter, text in exercise.options.items():
            body += f"\n  [bold]{letter}.[/]  {text}"

    console.print(
        Panel(
            body,
            title=f"[bold]{exercise.title}[/]  —  {subtitle}",
            border_style="blue",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )


def display_result(result: EvaluationResult) -> None:
    """Render evaluation result — with dimension table for writeup exercises."""
    color = "green" if result.passed else "red"
    icon = "✓" if result.passed else "✗"
    status = "PASSED" if result.passed else "FAILED"
    score_pct = f"{result.score * 100:.0f}%"

    title = f"[{color}][bold]{icon} {status}[/bold][/]  —  Score: [{color}]{score_pct}[/]"

    if result.dimension_scores:
        table = Table(box=box.SIMPLE, show_header=True, header_style="bold")
        table.add_column("Dimension", style="cyan", min_width=12)
        table.add_column("Score", justify="right", min_width=6)
        table.add_column("Feedback")
        for dim in result.dimension_scores:
            pct = f"{dim.score * 100:.0f}%"
            row_color = "green" if dim.score >= 0.6 else "yellow" if dim.score >= 0.3 else "red"
            table.add_row(dim.name, f"[{row_color}]{pct}[/]", dim.feedback)

        console.print(Panel(table, title=title, border_style=color, box=box.ROUNDED))
        if result.feedback:
            console.print(f"\n[dim]{result.feedback}[/]")
    else:
        console.print(
            Panel(result.feedback, title=title, border_style=color, box=box.ROUNDED)
        )


def display_progress_banner(
    current: int,
    total: int,
    passed: int,
    average_score: float,
) -> None:
    """Compact one-line progress bar shown between exercises."""
    failed = current - passed
    score_pct = f"{average_score * 100:.0f}%"

    passed_str = f"[green]{passed} passed[/]"
    failed_str = f"[red]{failed} failed[/]" if failed else ""
    parts = [f"[bold]{current}/{total}[/] done", passed_str]
    if failed_str:
        parts.append(failed_str)
    parts.append(f"avg [bold]{score_pct}[/]")

    console.print()
    console.print(Rule("  ·  ".join(parts), style="dim"))
    console.print()


def display_session_summary(session) -> None:  # type: ignore[type-arg]
    """Full session summary table shown after all exercises are complete."""
    from learnforge.core.session import Session  # local import avoids circular

    assert isinstance(session, Session)

    passed = session.passed_count
    total = session.total
    avg = session.average_score
    avg_pct = f"{avg * 100:.0f}%"

    pass_color = "green" if passed == total else "yellow" if passed > 0 else "red"
    summary_line = (
        f"[{pass_color}][bold]{passed}/{total}[/bold] exercises passed[/]"
        f"  ·  Average score: [{pass_color}][bold]{avg_pct}[/bold][/]"
    )

    table = Table(box=box.SIMPLE_HEAD, show_header=True, header_style="bold dim")
    table.add_column("#", justify="right", style="dim", min_width=2)
    table.add_column("Title", min_width=24)
    table.add_column("Type", style="cyan", min_width=10)
    table.add_column("Score", justify="right", min_width=6)
    table.add_column("Answer / Submission", min_width=28)
    table.add_column("Result", min_width=8)

    prev_topic: str | None = None
    for i, attempt in enumerate(session.attempts, 1):
        # Insert a topic section header whenever the topic changes.
        if attempt.topic != prev_topic:
            if prev_topic is not None:
                table.add_section()
            label = attempt.topic or "General"
            table.add_row("", f"[bold dim]{label}[/]", "", "", "", "")
            prev_topic = attempt.topic

        score_pct = f"{attempt.score * 100:.0f}%"
        s_color = "green" if attempt.score >= 0.7 else "yellow" if attempt.score >= 0.4 else "red"
        icon = "[green]✓ PASS[/]" if attempt.passed else "[red]✗ FAIL[/]"

        sub = attempt.submission.replace("\n", " ").strip()
        if len(sub) > 40:
            sub = sub[:37] + "…"

        table.add_row(
            str(i),
            attempt.title,
            attempt.exercise_type,
            f"[{s_color}]{score_pct}[/]",
            f"[dim]{sub}[/]",
            icon,
        )

    console.print()
    console.print(Panel(table, title=f"[bold]Session Complete[/]  —  {summary_line}", box=box.ROUNDED))


def display_error(message: str) -> None:
    console.print(f"[bold red]Error:[/bold red] {message}")


def display_info(message: str) -> None:
    console.print(f"[dim]{message}[/]")


def display_starter_code(code: str) -> None:
    console.print(Panel(code, title="Starter code", border_style="dim", box=box.SIMPLE))
