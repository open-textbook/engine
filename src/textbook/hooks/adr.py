"""Expand ``:::adr NNNN`` into a citation of a decision record.

The record is the file ``NNNN-*.md`` in the collection's ``adr_dir``; its title is
the record's own first ``#`` heading, so a citation cannot drift from the record it
names. With ``adr_base_url`` set the citation links to the record: the URL is the
base followed by the file's stem and a slash, or, when the base holds ``{``, the base
formatted with ``number``, ``stem`` and ``file``. Without it the citation is plain
text. An unknown number, or two records with one number, fails the build.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from .. import config as cfg
from . import _stash

DIRECTIVE = re.compile(r"^ {0,3}:::[ \t]*adr[ \t]+(\S+)[ \t]*$", re.M)
NUMBERED = re.compile(r"^(\d+)-.+\.md$")
HEADING = re.compile(r"^#[ \t]+(.+?)[ \t#]*$")
CODE = re.compile(r"`([^`]+)`")


class RecordError(ValueError):
    """A ``:::adr`` directive that names no single record."""


def records(directory: Path) -> dict[int, list[Path]]:
    found: dict[int, list[Path]] = {}
    for path in sorted(directory.glob("*.md")):
        match = NUMBERED.match(path.name)
        if match:
            found.setdefault(int(match.group(1)), []).append(path)
    return found


def title_of(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        closing = next((n for n, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
        start = (closing or 0) + 1
    for line in lines[start:]:
        match = HEADING.match(line)
        if match:
            return match.group(1).strip()
    raise RecordError(f"{path.name}: the record has no `# ` title")


def href(base: str, path: Path, number: int) -> str:
    if "{" in base:
        return base.format(number=f"{number:04d}", stem=path.stem, file=path.name)
    return f"{base.rstrip('/')}/{path.stem}/"


def render(raw: str, page, config) -> str:
    where = getattr(page.file, "src_path", "page")
    directory = cfg.adr_dir(config)
    if directory is None or not directory.is_dir():
        raise RecordError(
            f"{where}: :::adr {raw}: no decision records; set collection.yaml → adr_dir "
            f"to a directory (looked for {directory})"
        )
    if not raw.isdigit():
        raise RecordError(f"{where}: :::adr {raw}: expected a record number")
    number = int(raw)
    matches = records(directory).get(number, [])
    if not matches:
        raise RecordError(f"{where}: :::adr {raw}: no record {number:04d} in {directory}")
    if len(matches) > 1:
        names = ", ".join(path.name for path in matches)
        raise RecordError(f"{where}: :::adr {raw}: {len(matches)} records share the number ({names})")
    path = matches[0]
    title = CODE.sub(r"<code>\1</code>", html.escape(title_of(path), quote=False))
    label = (
        f'<span class="tb-adr__id">ADR-{number:04d}</span>: '
        f'<span class="tb-adr__title">{title}</span>'
    )
    base = cfg.adr_base_url(config)
    if base:
        target = html.escape(href(base, path, number), quote=True)
        cited = f'<a class="tb-adr__link" href="{target}">{label}</a>'
    else:
        cited = f"<cite>{label}</cite>"
    return f'<p class="tb-adr">{cited}</p>'


def on_page_markdown(markdown, page, config):
    if ":::" not in markdown or "adr" not in markdown:
        return markdown
    return DIRECTIVE.sub(
        lambda match: _stash.put(page, render(match.group(1), page, config)), markdown
    )
