"""Set finished HTML aside during the Markdown hooks and put it back afterwards.

Highlighted code, a source include and a diagram are finished HTML. Left in the
Markdown they would meet ``mathlt`` (a ``$`` in a shell line is not maths), the
``md_in_html`` parser (a blank line inside ``<pre>`` ends a raw block) and every
later hook that scans text. So a hook stores the markup on the page and leaves a
one-line placeholder that Markdown passes through as an empty block element;
``restore`` swaps the markup back in after every content hook has run.
"""

from __future__ import annotations

import re

ATTRIBUTE = "data-tb-stash"
TOKEN = re.compile(rf'(?:<p>\s*)?<div {ATTRIBUTE}="(\d+)"></div>(?:\s*</p>)?')


def _store(page) -> list[str]:
    store = getattr(page, "tb_stash", None)
    if store is None:
        store = []
        page.tb_stash = store
    return store


def put(page, markup: str) -> str:
    """Store ``markup`` for ``page`` and return its placeholder, a block of its own."""
    store = _store(page)
    store.append(markup)
    return f'\n<div {ATTRIBUTE}="{len(store) - 1}"></div>\n'


def counter(page, name: str) -> int:
    """The next number in a per-page sequence, for ids that must be unique on a page."""
    counters = getattr(page, "tb_counters", None)
    if counters is None:
        counters = {}
        page.tb_counters = counters
    counters[name] = counters.get(name, 0) + 1
    return counters[name]


def restore(content: str, page) -> str:
    """Replace every placeholder with the markup it stands for."""
    store = getattr(page, "tb_stash", None)
    if not store:
        return content
    return TOKEN.sub(lambda match: store[int(match.group(1))], content)


def on_page_content(content, page, config):
    return restore(content, page)
