"""Highlight fenced code and turn ```` ```mermaid ```` fences into diagrams.

Every fence is set aside (``_stash``) as finished HTML, so nothing after this hook
reads code as prose. A fence with a language is highlighted on the server and gets a
copy control; one without is the plain ``<pre><code>`` Markdown would have written.

A ``mermaid`` fence becomes a ``figure.tb-diagram`` holding the diagram's source as
text. That text is the page's content with scripting off; ``assets/docs/diagrams.js``
draws the diagram over it where scripting is on.

Fences follow CommonMark: up to three spaces of indent, a run of three or more
backticks or tildes, closed by a run of the same character at least as long. An
unclosed fence runs to the end of the page.
"""

from __future__ import annotations

import html
import re

from .. import highlight
from . import _stash

FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})[ \t]*([^`\s]*)[^`\n]*$")
DIAGRAM = "mermaid"


def _closes(line: str, fence: str) -> bool:
    stripped = line.strip()
    return (
        len(line) - len(line.lstrip(" ")) <= 3
        and len(stripped) >= len(fence)
        and set(stripped) == {fence[0]}
    )


def _strip_indent(lines: list[str], indent: int) -> str:
    out = []
    for line in lines:
        drop = min(indent, len(line) - len(line.lstrip(" ")))
        out.append(line[drop:])
    return "\n".join(out)


def diagram(source: str, page) -> str:
    number = _stash.counter(page, "diagram")
    return (
        f'<figure class="tb-diagram" id="diagram-{number}" data-tb-diagram>'
        f'<pre class="tb-diagram__source"><code>{html.escape(source.strip(), quote=False)}'
        "</code></pre></figure>"
    )


def block(source: str, language: str, page) -> str:
    if not language:
        return f"<pre><code>{html.escape(source.rstrip(chr(10)) + chr(10), quote=False)}</code></pre>"
    number = _stash.counter(page, "code")
    return f'<div class="tb-code">{highlight.code_block(source, language, f"code-{number}")}</div>'


def transform(markdown: str, page) -> str:
    lines = markdown.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        match = FENCE.match(lines[i])
        if not match:
            out.append(lines[i])
            i += 1
            continue
        indent, fence, language = len(match.group(1)), match.group(2), match.group(3).lower()
        body: list[str] = []
        j = i + 1
        while j < len(lines) and not _closes(lines[j], fence):
            body.append(lines[j])
            j += 1
        source = _strip_indent(body, indent)
        markup = diagram(source, page) if language == DIAGRAM else block(source, language, page)
        out.append(_stash.put(page, markup))
        i = j + 1
    return "\n".join(out)


def on_page_markdown(markdown, page, config):
    if "```" not in markdown and "~~~" not in markdown:
        return markdown
    return transform(markdown, page)
