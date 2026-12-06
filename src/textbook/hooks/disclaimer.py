"""Expand the line-anchored ``:::disclaimer`` directive into the book's short note.

The note is a native ``<details>`` element: a reader sees the summary, opens it
only if they want the detail, and nothing needs JavaScript. That is the same
Tier-0 rule ``:::prove`` and ``:::deeper`` obey, and the reason this is a page
element rather than a dialog.

The wording is owned by ``textbook.legal``, not by this hook, so a correction to
the disclaimer reaches every book at once and the About page and the home-page
note cannot drift apart. The book is read from the build's config for the same
reason: a note that does not assume a course belongs to a book that is not one,
and only the book can say which it is.
"""

from __future__ import annotations

import re

from .. import config as cfg
from .. import legal
from ._fences import transform_outside_fences

MARKER = re.compile(r"^:::[ \t]*disclaimer[ \t]*$", re.M)


def on_page_markdown(markdown: str, page, config) -> str:
    if ":::disclaimer" not in markdown:
        return markdown
    note = legal.disclaimer_html(cfg.book(config))
    return transform_outside_fences(markdown, lambda text: MARKER.sub(lambda _m: note, text))
