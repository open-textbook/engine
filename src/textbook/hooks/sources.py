"""Expand ``:::source <repo>/<path> [options]`` into a captioned, highlighted listing.

The file is read from the collection's sources root (``collection.yaml →
sources_root``, or ``TEXTBOOK_SOURCES_ROOT``), so a page quotes the code as it is
rather than a copy that drifts. Options:

- ``from="text" to="text"``: from the first line containing ``from`` through the
  first *later* line containing ``to``, inclusive. Either may be given alone.
- ``lines=a-b``: those lines, 1-based and inclusive (``lines=a`` is one line).
- ``lang=name``: the language; otherwise inferred from the file name.
- ``title="text"``: a caption shown above the provenance.

A missing file, a missing marker, a bad range, an unknown option or a path that
leaves the sources root fails the build: a quotation that cannot be found is a
broken page, not a warning.
"""

from __future__ import annotations

import html
import re
import shlex
import textwrap
from pathlib import Path

from .. import config as cfg
from .. import highlight
from . import _stash

DIRECTIVE = re.compile(r"^ {0,3}:::[ \t]*source(?:[ \t]+(.*?))?[ \t]*$", re.M)
OPTIONS = frozenset({"from", "to", "lines", "lang", "title"})
RANGE = re.compile(r"^(\d+)(?:-(\d+))?$")


class SourceError(ValueError):
    """A ``:::source`` directive the build cannot honour."""


def parse(arguments: str, where: str) -> tuple[str, dict[str, str]]:
    try:
        words = shlex.split(arguments or "")
    except ValueError as err:
        raise SourceError(f"{where}: :::source {arguments!r}: {err}") from None
    if not words:
        raise SourceError(f"{where}: :::source needs <repo>/<path>")
    target, options = words[0], {}
    for word in words[1:]:
        key, sep, value = word.partition("=")
        if not sep or key not in OPTIONS:
            raise SourceError(
                f"{where}: :::source {target}: unknown option {word!r} "
                f"(options: {', '.join(sorted(OPTIONS))})"
            )
        if key in options:
            raise SourceError(f"{where}: :::source {target}: {key} is given twice")
        options[key] = value
    if "lines" in options and ({"from", "to"} & set(options)):
        raise SourceError(f"{where}: :::source {target}: use lines= or from/to, not both")
    return target, options


def resolve(root: Path | None, target: str, where: str) -> Path:
    if root is None:
        raise SourceError(
            f"{where}: :::source {target}: no sources root; set collection.yaml → "
            f"sources_root or {cfg.SOURCES_ROOT_ENV}"
        )
    if "/" not in target.strip("/"):
        raise SourceError(f"{where}: :::source {target}: expected <repo>/<path>")
    base = root.resolve()
    path = (base / target).resolve()
    if not path.is_relative_to(base):
        raise SourceError(f"{where}: :::source {target}: leaves the sources root")
    if not path.is_file():
        raise SourceError(f"{where}: :::source {target}: no such file under {base}")
    return path


def select(lines: list[str], options: dict[str, str], label: str) -> tuple[int, int]:
    """The 1-based inclusive line range the options name."""
    total = len(lines)
    if "lines" in options:
        match = RANGE.match(options["lines"])
        if not match:
            raise SourceError(f"{label}: lines={options['lines']!r} is not a-b")
        first = int(match.group(1))
        last = int(match.group(2) or first)
        if not 1 <= first <= last <= total:
            raise SourceError(
                f"{label}: lines={options['lines']} is outside 1-{total} or reversed"
            )
        return first, last
    first, last = 1, total
    if "from" in options:
        marker = options["from"]
        found = next((n for n, line in enumerate(lines, 1) if marker in line), None)
        if not marker or found is None:
            raise SourceError(f"{label}: from={marker!r} is not in the file")
        first = found
    if "to" in options:
        marker = options["to"]
        start = first + 1 if "from" in options else 1
        found = next(
            (n for n, line in enumerate(lines[start - 1 :], start) if marker in line), None
        )
        if not marker or found is None:
            after = f" after line {first}" if "from" in options else ""
            raise SourceError(f"{label}: to={marker!r} is not in the file{after}")
        last = found
    if total == 0:
        raise SourceError(f"{label}: the file is empty")
    return first, last


def caption(target: str, span: tuple[int, int] | None, title: str) -> str:
    repo, _, path = target.strip("/").partition("/")
    parts = [
        f'<span class="tb-code__repo">{html.escape(repo)}</span>',
        f'<span class="tb-code__path">{html.escape(path)}</span>',
    ]
    if span:
        parts.append(f'<span class="tb-code__lines">L{span[0]}-L{span[1]}</span>')
    source = '<span class="tb-code__source">' + " · ".join(parts) + "</span>"
    heading = f'<span class="tb-code__title">{html.escape(title)}</span> ' if title else ""
    return f'<figcaption class="tb-code__caption">{heading}{source}</figcaption>'


def render(arguments: str, page, config) -> str:
    where = getattr(page.file, "src_path", "page")
    target, options = parse(arguments, where)
    path = resolve(cfg.sources_root(config), target, where)
    label = f"{where}: :::source {target}"
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise SourceError(f"{label}: is not UTF-8 text") from None
    lines = text.splitlines()
    first, last = select(lines, options, label)
    whole = first == 1 and last == len(lines) and not ({"from", "to", "lines"} & set(options))
    code = textwrap.dedent("\n".join(lines[first - 1 : last]))
    language = highlight.lexer_name(options.get("lang", ""), path.name)
    if options.get("lang") and not language:
        language = options["lang"]
    number = _stash.counter(page, "code")
    return (
        '<figure class="tb-code tb-code--source">'
        f"{caption(target, None if whole else (first, last), options.get('title', ''))}"
        f"{highlight.code_block(code, language, f'code-{number}')}"
        "</figure>"
    )


def on_page_markdown(markdown, page, config):
    if ":::" not in markdown or "source" not in markdown:
        return markdown
    return DIRECTIVE.sub(
        lambda match: _stash.put(page, render(match.group(1) or "", page, config)),
        markdown,
    )
