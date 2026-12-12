"""The collection's reader-facing legal pages, and the disclaimer every book carries.

Why this is a module rather than prose in each book
---------------------------------------------------

The disclaimer, the terms of use and the acknowledgements are about the
**collection**, not about one book. A reader who moves from GCSE Mathematics to
Leaving Certificate Physics must meet the same promise, and a correction to it
must not have to be made eleven times. So the wording lives here, beside the
generator that renders it, in the same way the About page's own prose lives in
``scaffold.py``.

The disclaimer is deliberately short and calm. It says three things a reader
needs: what kind of book this is, that no book is perfect, and that the law does
not let an author promise more than it can. The full terms carry the legal
wording; the book page carries the sentence a reader will actually read.

What kind of book it is comes from ``book.yaml``, not from a list of book ids. A
book that names no awarding body is not a course, so it is not told about a
teacher it does not have, and a book that declares no oracle is not told that a
computer checked its answers.

The text is not legal advice, and it is not a substitute for a solicitor
reviewing the wording for the author's own jurisdiction. ``research/legal/``
records the precedents and the limits of what a disclaimer can do.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field

from . import book as books
from . import yamlio

LAST_UPDATED = "6 December 2026"

DEFAULT_CONTACT_URL = "https://github.com/open-textbook/portal/issues/new"

DEFAULT_CODE_LICENCE = {
    "name": "GNU Affero General Public License, version 3 or later",
    "url": "https://github.com/open-textbook/engine/blob/main/LICENSE",
}


def imprint() -> bool:
    """Whether the collection publishes under the Open.Textbook imprint.

    ``collection.yaml → imprint: false`` is a site that is not part of the project:
    it gets no terms or acknowledgements pages, no "who made it", no disclaimer and
    no project issue tracker, and says only what its own configuration says.
    """
    return books.load_collection().get("imprint", True) is not False


def contact_url() -> str:
    """Where a reader reports a mistake, from ``collection.yaml`` if it says.

    Without the imprint there is no project tracker to fall back to, so the answer
    is the empty string unless the collection names one.
    """
    value = books.load_collection().get("contact_url")
    if isinstance(value, str) and value:
        return value
    return DEFAULT_CONTACT_URL if imprint() else ""


def _licence_entry(key: str, default: dict[str, str] | None = None) -> dict[str, str]:
    """One licence as ``{name, url}``, from ``collection.yaml``.

    The collection decides its licences, because they cover every book in it and
    a licence that is written in code drifts from the one in ``LICENSE``. A
    plain string is a name with no URL, which is still worth printing.
    """
    value = books.load_collection().get(key)
    if isinstance(value, str) and value.strip():
        return {"name": value.strip(), "url": ""}
    if isinstance(value, dict):
        name = str(value.get("name") or "").strip()
        url = str(value.get("url") or "").strip()
        if name:
            return {"name": name, "url": url}
    return dict(default) if default else {"name": "", "url": ""}


def _licence_html(key: str, fallback: str, default: dict[str, str] | None = None) -> str:
    entry = _licence_entry(key, default)
    name = entry["name"] or fallback
    return _link(entry["url"], name) if entry["url"] else html.escape(name)

COURSE_SUMMARY = "Using this book alongside your course"
STANDALONE_SUMMARY = "Using this book"


def _is_a_course(book: books.Book) -> bool:
    """Whether this book prepares a reader for an examination.

    The declaration that answers this is ``book.yaml → boards``: the bodies that
    publish the specifications the book follows. A book that names none follows
    no specification, so the sentences about a board and a teacher are not true of
    it. `maths-applied` names none, and neither reference work does; every course
    in the collection names at least one.
    """
    return bool(book.boards)


_LIABILITY = (
    "the author accepts no liability for any incorrect information in this book,",
    "or for any loss arising from using it or relying on it. Nothing in this note",
    "limits your statutory rights, or any liability that cannot lawfully be excluded.",
)


def _accuracy(book: books.Book) -> list[str]:
    """What was checked, before the liability position.

    A book with an oracle has a verified problem bank behind it, and may say a
    computer checked the answers. A book that declares none has no answers to
    check — the arithmetic in `maths-applied` is the reader's, and the map's
    claims rest on its sources — so it must not make that claim.
    """
    if book.oracles:
        opening = [
            "We check the answers with a computer and read the pages carefully, but no",
            "book is perfect. To the extent the law allows,",
        ]
    else:
        opening = [
            "There are no answers to check, and we read the pages carefully. No book is",
            "perfect. To the extent the law allows,",
        ]
    return opening + list(_LIABILITY)


def disclaimer_lines(book: books.Book) -> list[str]:
    """The disclaimer as Markdown lines, wrapped for the About page.

    ``scaffold.colophon_page`` inserts these under a heading of its own. The
    links are root-absolute because the About page is nested several directories
    deep inside a book, while the terms and acknowledgements are collection
    pages at the site root.

    The book is not optional: the promise differs between a course and a work
    that is not one, and a default would make the wrong promise silently.
    """
    course = _is_a_course(book)
    if course:
        lines = [
            "This book is a study companion. It builds on what your school or college",
            "provides. It is not a replacement for your teacher, your lessons, or your",
            "exam board's current specification.",
            "",
        ]
    else:
        lines = [
            "This book is not a course. You can read it whether or not you are",
            "studying one.",
            "",
        ]
    lines += _accuracy(book) + [""]
    if course:
        lines += [
            "If this book disagrees with your specification or your teacher, follow",
            "them. Please report the mistake so it can be corrected.",
            "",
            "The [terms of use](/terms/) explain this in more detail. The",
            "[acknowledgements](/acknowledgements/) credit the sources and software",
            "the collection rests on.",
        ]
    else:
        lines += [
            "The sources behind this book are named in the",
            "[acknowledgements](/acknowledgements/). If something here is",
            "wrong, please report the mistake so it can be corrected.",
            "",
            "The [terms of use](/terms/) explain this in more detail.",
        ]
    return lines


def disclaimer_html(book: books.Book) -> str:
    """The compact, expandable note on a book's home page.

    A native ``<details>`` element: no script, no runtime, and a reader with
    JavaScript off still sees the summary and can open it. The link is to the
    book's own source path, which the pipeline rewrites to the published URL.

    It says the same three things as the About page's note, in the same voice, so
    a book's two notes cannot make different promises.
    """
    course = _is_a_course(book)
    summary = COURSE_SUMMARY if course else STANDALONE_SUMMARY
    if book.oracles:
        accuracy = "We check the answers, but no book is perfect."
    else:
        accuracy = (
            "There are no answers to check, and we read the pages carefully. "
            "No book is perfect."
        )
    if course:
        body = (
            "<p>This book is a study companion. It builds on what your school or "
            "college provides, and it is not a replacement for your teacher, your "
            "lessons, or your exam board's current specification.</p>\n"
            f"<p>{accuracy} If something here disagrees with your specification or "
            "your teacher, follow them.</p>\n"
        )
    else:
        body = (
            "<p>This book is not a course. You can read it whether or not you are "
            "studying one.</p>\n"
            f"<p>{accuracy} If something here is wrong, report it.</p>\n"
        )
    return (
        '<details class="disclaimer">\n'
        f"<summary>{html.escape(summary)}</summary>\n"
        f"{body}"
        '<p><a href="colophon.md">Read the full note in About this book</a>.</p>\n'
        "</details>"
    )




def _link(url: str, text: str) -> str:
    return f'<a href="{html.escape(url, quote=True)}">{html.escape(text)}</a>'


def terms_html() -> str:
    """The collection's terms of use, as HTML for the root page.

    The structure follows what a free educational resource actually needs, and
    no more: what the book is not, what is checked, the warranty and liability
    position with its statutory carve-outs, the exam-board relationship, the
    licence, privacy, and how to report a mistake. It deliberately does not
    invent a company, a registered address, a paid service or an email route
    that the project does not have.
    """
    report = _link(contact_url(), "report a mistake")
    licence = _licence_html("licence", "the collection licence")
    code_licence = _licence_html(
        "code_licence", "the engine licence", DEFAULT_CODE_LICENCE
    )
    return "\n".join(
        [
            f'<p class="legal__updated">Last updated: {LAST_UPDATED}</p>',
            '<div class="legal__short">',
            "<p><strong>The short version.</strong> This is a free study companion. "
            "Use it alongside your school or college course, check anything that "
            "matters for an exam, and tell us when something is wrong.</p>",
            "</div>",
            "<h2>Who runs this site</h2>",
            "<p>Open.Textbook is an independent project by Leon Vaughan. The books "
            "are free to read. There are no accounts, no payments and no "
            "advertising.</p>",
            "<h2>Using this book</h2>",
            "<p>This book is a study companion. It is written to build on what your "
            "school, college or teacher provides. It is not a replacement for them, "
            "and it is not a scheme of work.</p>",
            "<p>No exam board or curriculum body has approved this book or supplies "
            "it. If you are a teacher, you decide whether a page suits your class. "
            "If you are a parent, you decide whether it suits your child.</p>",
            "<h2>Accuracy</h2>",
            "<p>The answers in each <strong>Practise</strong> set are checked by a "
            "computer before the book is published. That proves the algebra, not the "
            "explanation. The prose, worked examples and figures are written and read "
            "by hand.</p>",
            "<p>No book is perfect. Pages can be incomplete, out of date, or wrong. "
            "We correct mistakes when we find them, but we do not promise that the "
            "book matches your board's current specification, that it covers every "
            "question you will meet, or that it will improve your grade.</p>",
            "<p>For an exam, your current specification and your teacher's guidance "
            "are the authority. If they disagree with this book, follow them.</p>",
            "<h2>No warranty</h2>",
            "<p>To the extent the law allows, the book and this site are provided "
            "<em>as is</em> and <em>as available</em>. The author gives no warranty, "
            "express or implied, about accuracy, completeness, fitness for a "
            "particular purpose, or uninterrupted availability.</p>",
            "<h2>Limitation of liability</h2>",
            "<p>To the extent the law allows, the author accepts no liability for any "
            "incorrect information in the books, or for any loss or damage arising "
            "from using this site or relying on it. This includes indirect or "
            "consequential loss.</p>",
            "<p>Nothing in these terms excludes or limits liability that cannot "
            "lawfully be excluded or limited. In particular, nothing here excludes or "
            "limits liability for death or personal injury caused by negligence, for "
            "fraud or fraudulent misrepresentation, or your statutory rights as a "
            "consumer.</p>",
            "<h2>Exams, specifications and trade marks</h2>",
            "<p>AQA, Pearson Edexcel, OCR, NCCA, SEC and other names are the trade "
            "marks of their owners. They are used here to say which specification a "
            "page follows. Nothing here suggests that they endorse this book.</p>",
            "<p>Specification content, mark schemes and formulae sheets remain the "
            "property of the bodies that publish them. They are referred to, or "
            "reproduced, only as the law and their own terms allow. If you need the "
            "authoritative version, use the body's own document.</p>",
            "<h2>Licence and reuse</h2>",
            f"<p>The text and figures written for the books are licensed under "
            f"{licence}. The engine code is licensed under the {code_licence}. "
            "Third-party material keeps its own terms.</p>",
            "<p>You may share and adapt the books under those licences. You must give "
            "appropriate credit and link to the licence. The licence does not mean "
            "that the author endorses you or your version.</p>",
            "<h2>External links</h2>",
            "<p>The books link to specifications, articles and other websites. Those "
            "sites have their own terms and privacy policies. The author is not "
            "responsible for their content or for what they do with your data.</p>",
            "<h2>Privacy</h2>",
            "<p>The site has no accounts, no advertising and no analytics of its "
            "own. It stores your theme and colour-scheme choice in your browser. "
            "That choice is not sent to the author. The hosting provider may keep "
            "standard server logs for security and reliability.</p>",
            "<h2>Changes</h2>",
            "<p>The books change between editions. Pages may be corrected, added or "
            "removed. These terms may change too; the date at the top says when they "
            "last changed. The version on this page is the current one.</p>",
            "<h2>Governing law</h2>",
            "<p>These terms are governed by the law of England and Wales. Nothing in "
            "them removes a protection you have under the law of the country where "
            "you live.</p>",
            "<h2>Contact</h2>",
            f"<p>To {report} or ask about these terms, use the project's GitHub page: "
            f'{_link(contact_url(), contact_url().replace("https://", "").removesuffix("/new"))}. '
            "That route needs a free GitHub account. The project has no email "
            "address.</p>",
        ]
    )




@dataclass
class _Reference:
    """One source, as a reader needs to see it credited."""

    title: str
    url: str = ""
    ref: str = ""
    attribution: bool = False


@dataclass
class _BookSources:
    book: books.Book
    attributed: list[_Reference] = field(default_factory=list)
    background: list[_Reference] = field(default_factory=list)


def _sources(book: books.Book) -> dict:
    if not book.sources.is_file():
        return {}
    return yamlio.load_file(book.sources) or {}


def _reference(raw: dict) -> _Reference | None:
    title = str(raw.get("title") or "").strip()
    if not title:
        return None
    return _Reference(
        title=title,
        url=str(raw.get("url") or "").strip(),
        ref=str(raw.get("ref") or "").strip(),
        attribution=bool(raw.get("attribution")),
    )


def _book_sources() -> list[_BookSources]:
    out: list[_BookSources] = []
    for book in books.discover_books():
        entry = _BookSources(book)
        for raw in _sources(book).get("references") or []:
            if not isinstance(raw, dict):
                continue
            reference = _reference(raw)
            if reference is None:
                continue
            target = entry.attributed if reference.attribution else entry.background
            target.append(reference)
        if entry.attributed or entry.background:
            out.append(entry)
    return out


def _reference_html(reference: _Reference) -> str:
    title = html.escape(reference.title)
    if reference.url:
        title = f'<a href="{html.escape(reference.url, quote=True)}">{title}</a>'
    ref = (
        f' <span class="ack__ref">{html.escape(reference.ref)}</span>'
        if reference.ref
        else ""
    )
    return f"<li>{title}{ref}</li>"


def _references_html(references: list[_Reference]) -> list[str]:
    return ["<ul>", *[f"  {_reference_html(r)}" for r in references], "</ul>"]


SOFTWARE: tuple[tuple[str, str, str, str], ...] = (
    (
        "KaTeX",
        "https://katex.org/",
        "MIT",
        "renders the mathematics to MathML when the book is built",
    ),
    (
        "Pagefind",
        "https://pagefind.app/",
        "MIT",
        "builds the search index over the rendered pages",
    ),
    (
        "SymPy",
        "https://www.sympy.org/",
        "BSD-3-Clause",
        "checks the algebra in the problem banks",
    ),
    (
        "Python-Markdown",
        "https://python-markdown.github.io/",
        "BSD-3-Clause",
        "turns a page's Markdown into HTML",
    ),
    (
        "PyMdown Extensions",
        "https://facelessuser.github.io/pymdown-extensions/",
        "MIT",
        "provides the maths delimiters used on every page",
    ),
    (
        "Pygments",
        "https://pygments.org/",
        "BSD-2-Clause",
        "highlights the code listings when the book is built",
    ),
    (
        "Mermaid",
        "https://mermaid.js.org/",
        "MIT",
        "draws the diagrams in the reader's browser",
    ),
    (
        "PyYAML",
        "https://pyyaml.org/",
        "MIT",
        "reads the curriculum, book and source data",
    ),
    (
        "Python",
        "https://www.python.org/",
        "PSF-2.0",
        "runs the build and the verification tools",
    ),
    (
        "TypeScript",
        "https://www.typescriptlang.org/",
        "Apache-2.0",
        "compiles the figure kit and the site checks",
    ),
)


def acknowledgements_html() -> str:
    """The collection's acknowledgements, compiled from every book's sources.

    Two lists per book, because a source the book rests on and a book for
    further reading are not the same acknowledgement. The first is what the
    content is built from; the second is what a reader can go to next. Both are
    compiled from ``books/<id>/sources.yaml``, so a source added to a book
    reaches this page without a second edit.
    """
    report = _link(contact_url(), "report a mistake or an omission")
    licence = _licence_html("licence", "the collection licence")
    code_licence = _licence_html(
        "code_licence", "the engine licence", DEFAULT_CODE_LICENCE
    )
    lines: list[str] = [
        '<p class="legal__updated">Compiled from every book\'s '
        "<code>sources.yaml</code>.</p>",
        '<div class="legal__short">',
        "<p>These books rest on the work of teachers, subject bodies and "
        "researchers, and on open-source software. This page credits both.</p>",
        "</div>",
        "<h2>The books</h2>",
        "<p>Open.Textbook is written and assembled by Leon Vaughan. The text and "
        f"figures are licensed under {licence}. The engine is licensed under "
        f"{code_licence}. The sources below remain the property of their authors "
        "and publishers, and keep their own terms.</p>",
    ]
    for entry in _book_sources():
        lines.append('<section class="ack__book">')
        lines.append(f"<h3>{html.escape(entry.book.title)}</h3>")
        if entry.attributed:
            lines.append(
                '<p class="ack__label">Sources the book rests on</p>'
            )
            lines.extend(_references_html(entry.attributed))
        if entry.background:
            lines.append(
                '<p class="ack__label">Background and further reading</p>'
            )
            lines.extend(_references_html(entry.background))
        lines.append("</section>")
    lines += [
        "<h2>Software</h2>",
        "<p>The books are built and run with these open-source projects.</p>",
        '<ul class="ack__software">',
    ]
    for name, url, licence, role in SOFTWARE:
        lines.append(
            f"  <li>{_link(url, name)} "
            f'<span class="ack__ref">{html.escape(licence)}</span> — '
            f"{html.escape(role)}.</li>"
        )
    lines += [
        "</ul>",
        "<h2>Corrections</h2>",
        "<p>If a credit is missing, wrong, or out of date, please "
        f"{report} on the project's GitHub page. A correction to a credit is as "
        "welcome as a correction to a page.</p>",
    ]
    return "\n".join(lines)
