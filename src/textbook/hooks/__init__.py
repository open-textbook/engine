"""The engine's page hooks, composed in an explicit order.

Several hooks want the same event, so the order cannot be expressed by listing
files — it is stated once, here, and tested.

Order matters:

1. ``tier`` strips Higher-only blocks before anything else expands;
2. ``disclaimer`` expands ``:::disclaimer`` into the book's short note;
3. ``toc`` expands ``:::chapters`` from the curriculum;
4. ``figures`` expands ``:::figure`` and injects the loader;
5. ``proofs`` expands ``:::prove`` into a link to the shared proof book;
6. ``classes`` expands ``:::class`` into a link to the map of problem classes;
7. ``usedin`` expands ``:::used`` on a class page into the sections that name it;
8. ``deeper`` expands ``:::deeper`` into a link to this section's depth page;
9. ``problems`` expands ``:::problems`` / ``:::answers`` from the verified bank;
   ``contents`` expands ``:::contents`` into a list of the page's own headings, which is
   why it runs on rendered HTML rather than markdown — the ids are there;
10. ``systems`` expands ``:::systems`` into the system → class index;
11. ``callouts`` promotes ``> **Watch out.**`` and ``> **Check.**`` blockquotes
    into ``<aside class="callout ...">`` blocks while leaving every other
    blockquote untouched;
12. ``examples`` wraps each ``**Example N.**`` and its working in
    ``<section class="worked-example">``, after ``callouts`` so a callout ends one;
13. ``mathlt`` writes ``<`` inside maths as ``\\lt``, last of the markdown hooks, so no
    ``<x`` reaches ``md_in_html`` looking like a tag;
14. ``maths`` renders the ``$...$`` those hooks emitted — last, because it runs
    on rendered HTML rather than markdown.

``on_page_content``, in order: ``contents`` (it reads the headings while they still
carry their LaTeX), then ``opener`` (the chapter opener's kicker and pull quote, on
a chapter's own page), then ``maths``. The opener's *action* link is added by the
pipeline, which owns the reading order it comes from.

The reader-preference script is not a hook: ``prefs.snippet`` generates it and
both page templates carry the result, so the pipeline and the portal share one
implementation.
"""

from __future__ import annotations

from . import (
    callouts,
    classes,
    contents,
    deeper,
    disclaimer,
    examples,
    figures,
    maths,
    mathlt,
    opener,
    problems,
    proofs,
    systems,
    tier,
    toc,
    usedin,
)

__all__ = ["MARKDOWN_HOOKS", "on_page_markdown", "on_page_content"]

MARKDOWN_HOOKS = (
    tier,
    disclaimer,
    toc,
    figures,
    proofs,
    classes,
    usedin,
    deeper,
    problems,
    systems,
    callouts,
    examples,
    mathlt,
)


def on_page_markdown(markdown, page, config):
    for hook in MARKDOWN_HOOKS:
        markdown = hook.on_page_markdown(markdown, page, config)
    return markdown


def on_page_content(content, page, config):
    content = contents.on_page_content(content, page, config)
    content = opener.on_page_content(content, page, config)
    return maths.on_page_content(content, page, config)
