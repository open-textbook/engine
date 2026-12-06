"""Render an answer block from the problem bank.

The page never restates an answer by hand: `:::answers <bank>` is expanded at
build time from the same records CI verifies, so the reader and the proof cannot
drift apart.

A quantity is rendered as **plain text or HTML**, never ``$...$``. The maths hook
runs at build time, so an expression assembled for the reader would never reach
KaTeX; the booklet and the figures have both hit that trap. A physics answer
like ``0.0001 m^3`` is legible without any maths rendering at all.
"""

from __future__ import annotations

import html as html_lib

from .. import book as book_module

_QUANTITY_KINDS = frozenset(
    {"dimensions", "convert", "sigfigs", "uncertainty", "resolve", "gradient", "intercept", "area"}
)


def render_quantity(value, unit: str = "") -> str:
    """A quantity as plain text: ``render_quantity("0.0001", "m^3")``.

    No ``$...$`` is introduced. The unit is the author's string, shown exactly.
    """
    value_text = str(value).strip()
    unit_text = str(unit or "").strip()
    if value_text and unit_text:
        return f"{value_text} {unit_text}"
    return value_text or unit_text


def _answer_from_check(check: dict) -> str:
    """A units-oracle answer composed at build time, as plain text.

    Only a single value and unit are composed here; anything richer (a vector's
    components, a graph interval) is authored in ``answer_text``. A maths check
    falls through to the caller, which keeps rendering its raw answer string.
    """
    kind = check.get("kind")
    if kind not in _QUANTITY_KINDS:
        return ""
    if kind == "convert":
        return render_quantity(check.get("answer", ""), check.get("to", ""))
    if kind == "dimensions":
        answer = check.get("answer")
        if isinstance(answer, dict):
            return render_quantity(answer.get("value", ""), answer.get("unit", ""))
        if "si_value" in check:
            return render_quantity(check["si_value"], "")
        return ""
    if kind in ("sigfigs", "uncertainty"):
        answer = check.get("answer", check.get("result", ""))
        if answer == "" or answer is None:
            return ""
        return render_quantity(answer, check.get("unit", ""))
    return ""


def _step_line(step: dict) -> str:
    maths = step.get("expr") or step.get("equation") or ""
    text = step.get("text")
    if text:
        return f"- {text}  \n  ${maths}$"
    return f"- ${maths}$"


def rendered_answer(problem: dict) -> str:
    """The answer the reader will actually see, or ``""``.

    One function decides this, so the renderer and the verifier agree. A check of
    `kind: all` has no top-level `answer` — its values live in the sub-checks — so
    without `answer_text` there is nothing to render.
    """
    check = problem.get("check") or {}
    answer = problem.get("answer_text") or _answer_from_check(check)
    if not answer and not isinstance(check.get("answer"), dict):
        answer = check.get("answer", "")
    return str(answer or "").strip()


def render_problem(problem: dict, number: int) -> str:
    label = (problem.get("answer_label") or problem.get("statement", "")).strip()
    check = problem.get("check") or {}
    answer = rendered_answer(problem)
    steps = problem.get("steps") or []

    lines = [f"**{number}.** {label}".rstrip()]
    if steps:
        lines.append("")
        lines.extend(_step_line(step) for step in steps)
    elif check.get("kind") == "structured" and check.get("points") and not answer:
        lines.append("")
        lines.extend(f"- {point['text']}" for point in check["points"])
    if answer:
        lines.append("")
        # An answer with structure (a newline, or display maths) goes on its own lines,
        # or it folds into the label's paragraph.
        if "\n" in answer or "$$" in answer:
            lines.append("**Answer:**")
            lines.append("")
            lines.append(answer)
        else:
            lines.append(f"**Answer:** {answer}")
    return "\n".join(lines)


def render_problem_list(problems: list[dict]) -> str:
    """Numbered problem list, marked **H** for Higher-only questions."""
    lines = []
    for index, problem in enumerate(problems, 1):
        marker = " **H**" if problem.get("tier") == book_module.HIGHER_CODE else ""
        statement = problem.get("statement", "").strip().replace("\n", "\n   ")
        lines.append(f"{index}.{marker} {statement}")
    return "\n".join(lines) + "\n"


def render_answer_block(
    problems: list[dict],
    summary: str = "Answers and concise solutions",
    *,
    heading_id: str = "answers",
) -> str:
    items = "\n\n".join(
        f'<details markdown="1">\n<summary>{i}. Show the answer</summary>\n\n'
        f"{render_problem(problem, i)}\n\n</details>"
        for i, problem in enumerate(problems, 1)
    )
    heading = html_lib.escape(summary)
    hid = html_lib.escape(heading_id, quote=True)
    return (
        f'<section class="answers" aria-labelledby="{hid}" markdown="1">\n'
        f'<h2 id="{hid}">{heading}</h2>\n\n'
        f"{items}\n\n"
        "</section>"
    )
