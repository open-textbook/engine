"""Server-side syntax highlighting, shared by fenced code and ``:::source``.

Pygments writes short token classes (``k``, ``s2``, ``nt``) and no colour; the
stylesheet maps each class to a theme token, so the same markup is legible in every
bundle and both schemes. A language Pygments does not know is shown as plain text
rather than failing the build: the code is still exact, only uncoloured.
"""

from __future__ import annotations

import html

from pygments import highlight as _highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, get_lexer_for_filename
from pygments.util import ClassNotFound

_FORMATTER = HtmlFormatter(nowrap=True)

COPY_ICON = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" class="tb-copy__icon tb-copy__icon--copy">'
    '<path fill="currentColor" d="M16 1H4a2 2 0 0 0-2 2v14h2V3h12V1zm3 4H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2zm0 16H8V7h11v14z"/></svg>'
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" class="tb-copy__icon tb-copy__icon--done">'
    '<path fill="currentColor" d="M9 16.17 4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/></svg>'
)


def lexer_name(language: str = "", filename: str = "") -> str:
    """The Pygments alias for a language or a filename, or ``""`` when unknown."""
    try:
        if language:
            return get_lexer_by_name(language).aliases[0]
        if filename:
            return get_lexer_for_filename(filename).aliases[0]
    except (ClassNotFound, IndexError):
        return ""
    return ""


def language_label(language: str) -> str:
    """The language as a reader names it, for the copy button's accessible name."""
    try:
        return get_lexer_by_name(language).name
    except ClassNotFound:
        return language


def highlight(code: str, language: str) -> str:
    """``code`` as escaped HTML, with token spans when ``language`` is known."""
    try:
        lexer = get_lexer_by_name(language) if language else None
    except ClassNotFound:
        lexer = None
    if lexer is None:
        return html.escape(code, quote=False)
    return _highlight(code, lexer, _FORMATTER).rstrip("\n")


def code_block(code: str, language: str, code_id: str) -> str:
    """A highlighted ``<pre>`` with a copy control that the page runtime reveals.

    The control is ``hidden`` in the markup: with scripting off there is nothing it
    could do, so it is not offered. The status bubble sits beside the button, not in
    it, because a button's children are not announced.
    """
    code = code.rstrip("\n")
    css = f' class="language-{html.escape(language, quote=True)}"' if language else ""
    what = f"{language_label(language)} code" if language else "code"
    return (
        '<div class="tb-code__body">'
        f'<pre class="tb-code__pre" tabindex="0"><code id="{code_id}"{css}>'
        f"{highlight(code, language)}</code></pre>"
        '<span class="tb-copy" data-tb-copy hidden>'
        f'<button type="button" class="tb-copy__button" command="--copy" commandfor="{code_id}" '
        f'aria-label="Copy {html.escape(what, quote=True)}">{COPY_ICON}</button>'
        '<span class="tb-copy__tip" role="status"></span>'
        "</span></div>"
    )
