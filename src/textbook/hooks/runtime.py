"""Add the page runtimes a page's content needs, and only those.

Runs on rendered HTML, after the set-aside markup is restored, so it sees what the
page actually carries. ``docs.js`` enhances tabs, steps and copy controls;
``diagrams.js`` draws diagrams and fetches the diagram library itself, so a page
without a diagram never loads it. Both are modules: deferred, and run once however
many elements ask for them.
"""

from __future__ import annotations

from .. import config as cfg

DOCS = "assets/docs/docs.js"
DIAGRAMS = "assets/docs/diagrams.js"
DOCS_MARKERS = ("data-tb-tabs", "data-tb-steps", "data-tb-copy")
DIAGRAM_MARKER = "data-tb-diagram"


def needs(content: str) -> list[str]:
    wanted = []
    if any(marker in content for marker in DOCS_MARKERS):
        wanted.append(DOCS)
    if DIAGRAM_MARKER in content:
        wanted.append(DIAGRAMS)
    return wanted


def on_page_content(content, page, config):
    wanted = needs(content)
    if not wanted:
        return content
    prefix = cfg.root_prefix(page.url or "")
    scripts = "".join(f'\n<script type="module" src="{prefix}{path}"></script>' for path in wanted)
    return content + scripts + "\n"
