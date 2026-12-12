"""Expand the container directives: ``tabs``, ``steps``, ``why``, ``check``, ``faq``.

A container opens with ``:::name`` at the start of a line and closes at a line that is
exactly ``:::``. Containers do not nest; fenced code, ``:::source``, ``:::adr``, lists
and tables may sit inside any of them (code and sources are already set aside by the
hooks before this one, so nothing in a listing can open or close a container).

- ``:::tabs Title`` with ``::tab Label`` panels: views of one thing.
- ``:::steps Title`` with ``::step Label`` panels: a sequence, with a numbered
  overview of every stage.
- ``:::why Title``: a justification behind a native disclosure.
- ``:::check Question``: the question shown, the answer behind "Show answer".
- ``:::faq`` with ``?? Question`` entries: one disclosure per question.

The HTML is whole without scripting: every panel is in the page as a labelled
section, so Find in page, search indexing and print see all of it.
``assets/docs/docs.js`` turns tabs and steps into a tab interface where scripting is
on. Disclosures are ``<details>`` and need no script at all. Malformed structure (an
unclosed container, a nested one, a stray ``:::``, ``::tab`` or ``??``, content
before the first panel, an empty label) fails the build with the page and line.
"""

from __future__ import annotations

import html
import re

import markdown as markdown_lib

from . import _stash

KINDS = ("tabs", "steps", "why", "check", "faq")
OPEN = re.compile(r"^:::[ \t]*(" + "|".join(KINDS) + r")(?:[ \t]+(.*?))?[ \t]*$")
CLOSE = re.compile(r"^:::[ \t]*$")
ITEMS = {
    "tabs": re.compile(r"^::tab(?:[ \t]+(.*?))?[ \t]*$"),
    "steps": re.compile(r"^::step(?:[ \t]+(.*?))?[ \t]*$"),
    "faq": re.compile(r"^\?\?(?:[ \t]+(.*?))?[ \t]*$"),
}
ITEM_SYNTAX = {"tabs": "::tab", "steps": "::step", "faq": "??"}
TITLED = {"tabs": False, "steps": False, "why": True, "check": True, "faq": False}
PARAGRAPH = re.compile(r"^<p>(.*)</p>$", re.S)


class ContainerError(ValueError):
    """A container directive whose structure the build cannot render."""


def inline(text: str) -> str:
    """A label or title as inline HTML: code spans and emphasis, no block."""
    rendered = markdown_lib.markdown(text.strip(), output_format="html5")
    match = PARAGRAPH.match(rendered.strip())
    return match.group(1) if match else html.escape(text.strip())


def _items(kind: str, body: list[str], where: str, line: int) -> list[tuple[str, list[str]]]:
    pattern = ITEMS[kind]
    items: list[tuple[str, list[str]]] = []
    for offset, text in enumerate(body, 1):
        match = pattern.match(text)
        if match:
            label = (match.group(1) or "").strip()
            if not label:
                raise ContainerError(
                    f"{where}:{line + offset}: {ITEM_SYNTAX[kind]} needs a label"
                )
            items.append((label, []))
        elif items:
            items[-1][1].append(text)
        elif text.strip():
            raise ContainerError(
                f"{where}:{line + offset}: :::{kind} has content before its first "
                f"{ITEM_SYNTAX[kind]}"
            )
    if not items:
        raise ContainerError(f"{where}:{line}: :::{kind} has no {ITEM_SYNTAX[kind]} entries")
    return items


def _block(lines: list[str]) -> list[str]:
    return ["", *lines, ""]


def tabs(title: str, items, page) -> list[str]:
    base = f"tabs-{_stash.counter(page, 'tabs')}"
    out = [f'<div class="tb-tabs" id="{base}" data-tb-tabs markdown="1">']
    if title:
        out += ["", f'<p class="tb-tabs__title" id="{base}-title">{inline(title)}</p>']
    for number, (label, lines) in enumerate(items, 1):
        panel = f"{base}-{number}"
        out += [
            "",
            f'<section class="tb-tabs__panel" id="{panel}" aria-labelledby="{panel}-label" markdown="1">',
            "",
            f'<p class="tb-tabs__label" id="{panel}-label">{inline(label)}</p>',
            *_block(lines),
            "</section>",
        ]
    return [*out, "", "</div>"]


def steps(title: str, items, page) -> list[str]:
    base = f"steps-{_stash.counter(page, 'steps')}"
    total = len(items)
    out = [f'<div class="tb-steps" id="{base}" data-tb-steps markdown="1">']
    if title:
        out += ["", f'<p class="tb-steps__title" id="{base}-title">{inline(title)}</p>']
    overview = "".join(
        f'<li class="tb-steps__stage"><a class="tb-steps__link" href="#{base}-{number}">'
        f'<span class="tb-steps__name">{inline(label)}</span></a></li>'
        for number, (label, _lines) in enumerate(items, 1)
    )
    label_id = f' aria-labelledby="{base}-title"' if title else ' aria-label="Stages"'
    out += ["", f'<ol class="tb-steps__overview"{label_id}>{overview}</ol>']
    for number, (label, lines) in enumerate(items, 1):
        panel = f"{base}-{number}"
        out += [
            "",
            f'<section class="tb-steps__panel" id="{panel}" aria-labelledby="{panel}-label" markdown="1">',
            "",
            f'<p class="tb-steps__label" id="{panel}-label">'
            f'<span class="tb-steps__number">Step {number} of {total}</span> '
            f'<span class="tb-steps__name">{inline(label)}</span></p>',
            *_block(lines),
            "</section>",
        ]
    return [*out, "", "</div>"]


def why(title: str, body: list[str], page) -> list[str]:
    return [
        '<details class="tb-why" markdown="1">',
        f"<summary>{inline(title)}</summary>",
        *_block(body),
        "</details>",
    ]


def check(question: str, body: list[str], page) -> list[str]:
    return [
        '<div class="tb-check" markdown="1">',
        "",
        f'<p class="tb-check__question"><span class="tb-check__kind">Check</span> {inline(question)}</p>',
        "",
        '<details class="tb-check__answer" markdown="1">',
        "<summary>Show answer</summary>",
        *_block(body),
        "</details>",
        "",
        "</div>",
    ]


def faq(items, page) -> list[str]:
    out = ['<div class="tb-faq" markdown="1">']
    for question, lines in items:
        out += [
            "",
            '<details class="tb-faq__item" markdown="1">',
            f"<summary>{inline(question)}</summary>",
            *_block(lines),
            "</details>",
        ]
    return [*out, "", "</div>"]


def render(kind: str, title: str, body: list[str], page, where: str, line: int) -> list[str]:
    if TITLED[kind] and not title:
        raise ContainerError(f"{where}:{line}: :::{kind} needs a title on its opening line")
    if kind == "faq" and title:
        raise ContainerError(f"{where}:{line}: :::faq takes no title; put questions on ?? lines")
    if kind == "tabs":
        return tabs(title, _items(kind, body, where, line), page)
    if kind == "steps":
        return steps(title, _items(kind, body, where, line), page)
    if kind == "faq":
        return faq(_items(kind, body, where, line), page)
    if not any(text.strip() for text in body):
        raise ContainerError(f"{where}:{line}: :::{kind} is empty")
    return (why if kind == "why" else check)(title, body, page)


def transform(text: str, page) -> str:
    where = getattr(page.file, "src_path", "page")
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        opened = OPEN.match(line)
        if not opened:
            if CLOSE.match(line):
                raise ContainerError(f"{where}:{i + 1}: ::: closes no open container")
            for kind, pattern in ITEMS.items():
                if pattern.match(line) and kind != "faq":
                    raise ContainerError(
                        f"{where}:{i + 1}: {ITEM_SYNTAX[kind]} outside a :::{kind} container"
                    )
            out.append(line)
            i += 1
            continue
        kind, title = opened.group(1), (opened.group(2) or "").strip()
        start = i + 1
        j = start
        while j < len(lines) and not CLOSE.match(lines[j]):
            if OPEN.match(lines[j]):
                raise ContainerError(
                    f"{where}:{j + 1}: :::{OPEN.match(lines[j]).group(1)} inside "
                    f":::{kind} (line {start}); containers do not nest"
                )
            for other, pattern in ITEMS.items():
                if other != kind and pattern.match(lines[j]) and other != "faq":
                    raise ContainerError(
                        f"{where}:{j + 1}: {ITEM_SYNTAX[other]} inside :::{kind}"
                    )
            j += 1
        if j == len(lines):
            raise ContainerError(f"{where}:{start}: :::{kind} is never closed with :::")
        out += ["", *render(kind, title, lines[start:j], page, where, start), ""]
        i = j + 1
    return "\n".join(out)


def on_page_markdown(markdown, page, config):
    if ":::" not in markdown and "::tab" not in markdown and "::step" not in markdown:
        return markdown
    return transform(markdown, page)
