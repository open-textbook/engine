"""The linter's internal-word table keeps the narrow sense of "the bank".

``INTERNAL_PHRASES`` gates words of ours that must never reach the reader. "The
bank" is one of ours — a problem bank — but it is also ordinary English, and a
chapter may legitimately write "the bank adds interest" or "the far bank of the
river". A rule that cannot tell those apart reports a page that is not there,
which trains the author to ignore the gate.

These pin both halves: the English word passes, the internal phrase is caught.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from textbook import lint
from textbook.book import Book


def internal_findings(tmp_path: Path, monkeypatch, text: str) -> list[str]:
    """Lint one authored page and return its ``voice:internal`` examples."""
    findings, examples = lint_page(tmp_path, monkeypatch, text)
    return examples.get("voice:internal", [])


def lint_page(tmp_path: Path, monkeypatch, text: str):
    """Lint one authored page and return (findings, examples)."""
    (tmp_path / "curriculum.yaml").write_text("chapters: []\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "page.md").write_text(text, encoding="utf-8")
    book = Book(
        id="fixture",
        title="Fixture",
        qualification="GCSE",
        subject="Mathematics",
        description="",
        root=tmp_path,
    )
    findings: Counter = Counter()
    examples: dict[str, list[str]] = {}
    lint.lint(book, fix=False, findings=findings, examples=examples)
    return findings, examples


@pytest.mark.parametrize(
    "sentence",
    [
        "Each year the bank adds 5% interest to the account.",
        "A swimmer heads for the far bank of the river.",
        "The bank of England sets the interest rate.",
    ],
)
def test_the_english_word_bank_is_not_an_internal_word(
    tmp_path, monkeypatch, sentence
):
    assert internal_findings(tmp_path, monkeypatch, f"# Page\n\n{sentence}\n") == []


@pytest.mark.parametrize(
    "sentence",
    [
        "The answers come from the problem bank.",
        "The questions in the bank of problems are checked.",
    ],
)
def test_the_internal_bank_phrases_are_still_reported(tmp_path, monkeypatch, sentence):
    examples = internal_findings(tmp_path, monkeypatch, f"# Page\n\n{sentence}\n")
    assert examples, f"{sentence!r} is no longer reported as an internal word"




def test_multiline_display_maths_is_not_linted_as_prose(tmp_path, monkeypatch):
    """A ``$$ … $$`` block spans lines, so it is masked as a whole.

    ``\\color{red}`` inside display maths is not a US spelling and ``\\,`` is not a
    missing space.
    """
    text = (
        "# Page\n"
        "\n"
        "Some prose that is fine.\n"
        "\n"
        "$$\n"
        "\\color{red} x \\, y = 1\n"
        "$$\n"
        "\n"
        "This is obviously wrong.\n"
        "More prose.\n"
    )
    findings, examples = lint_page(tmp_path, monkeypatch, text)
    assert "style:us-spelling" not in findings, examples.get("style:us-spelling")
    assert "mechanics:missing-space" not in findings, examples.get("mechanics:missing-space")


def test_removing_display_maths_keeps_the_line_numbers(tmp_path, monkeypatch):
    """The lines a match held become blank lines, not nothing.

    Otherwise every finding after a display block would cite a line number a
    reader would find empty, and the report would be unusable.
    """
    text = (
        "# Page\n"
        "\n"
        "$$\n"
        "x = 1\n"
        "$$\n"
        "\n"
        "This is obviously wrong.\n"
    )
    _findings, examples = lint_page(tmp_path, monkeypatch, text)
    assert any(":7:" in where for where in examples.get("voice:style-word", [])), examples




def style_findings(tmp_path: Path, monkeypatch, text: str) -> list[str]:
    """Lint one authored page and return its ``voice:style-word`` examples."""
    findings, examples = lint_page(tmp_path, monkeypatch, text)
    return examples.get("voice:style-word", [])


@pytest.mark.parametrize(
    "sentence",
    [
        "A naive model assumes the road is flat.",
        "This is a toy model of the suspension.",
    ],
)
def test_a_model_called_naive_or_a_toy_is_reported(tmp_path, monkeypatch, sentence):
    assert style_findings(tmp_path, monkeypatch, f"# Page\n\n{sentence}\n"), (
        f"{sentence!r} is no longer reported as a style word"
    )


@pytest.mark.parametrize(
    "sentence",
    [
        "The naive error bar is then too small, sometimes by a factor of a hundred.",
        "A toy car of mass 0.50 kg moves at 2.0 m/s.",
    ],
)
def test_the_ordinary_senses_of_naive_and_toy_are_not_reported(
    tmp_path, monkeypatch, sentence
):
    assert style_findings(tmp_path, monkeypatch, f"# Page\n\n{sentence}\n") == []


def test_real_full_and_properly_are_a_note_not_a_rule(tmp_path, monkeypatch):
    """The measurement is the argument, so the decision is pinned.

    625 uses of ``real``, 5,353 of ``full`` and 9 of ``properly`` in the collection
    are ordinary English. A blanket word rule is what would fire on them, so a rule
    added here has to argue with these counts rather than with this test.
    """
    text = (
        "# Page\n\n"
        "The real roots are real numbers, and the full travel is 40 mm.\n"
        "Work out the real length of the path properly.\n"
    )
    assert style_findings(tmp_path, monkeypatch, text) == []




def test_the_collection_is_lint_clean():
    """Every authored page in every book passes, so a new finding fails CI."""
    from textbook import book as books

    findings: Counter = Counter()
    examples: dict[str, list[str]] = {}
    for book in books.discover_books():
        lint.lint(book, fix=False, findings=findings, examples=examples)
    assert not findings, "\n".join(
        f"{category}: {count}  e.g. {examples[category][0]}"
        for category, count in findings.most_common()
    )


def test_a_finding_makes_the_command_fail(tmp_path, monkeypatch):
    """`main` exits non-zero when a book has a finding, and zero when it does not."""
    (tmp_path / "curriculum.yaml").write_text("chapters: []\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    page = docs / "page.md"

    page.write_text("# Page\n\nThis is fine.\n", encoding="utf-8")
    monkeypatch.setattr(lint.books, "discover_books", lambda: [_fixture_book(tmp_path)])
    monkeypatch.setattr("sys.argv", ["lint"])
    assert lint.main() == 0

    page.write_text("# Page\n\nThis is obviously fine.\n", encoding="utf-8")
    assert lint.main() == 1


def _fixture_book(root: Path) -> Book:
    return Book(
        id="fixture",
        title="Fixture",
        qualification="GCSE",
        subject="Mathematics",
        description="",
        root=root,
    )



LONG_SENTENCE = (
    "Each of the words in this deliberately long sentence is here to make the total "
    "length cross the ceiling that the rule applies to a paragraph of prose when it "
    "is wrapped across several lines by the author."
)


def wrapped(text: str) -> str:
    """The sentence as the pages write it: hard-wrapped near 80 columns."""
    words = text.split()
    lines, line = [], ""
    for word in words:
        if len(line) + len(word) + 1 > 72:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    return "\n".join(lines)


def test_a_wrapped_long_sentence_is_one_finding(tmp_path, monkeypatch):
    text = f"# Page\n\n{wrapped(LONG_SENTENCE)}\n"
    findings, examples = lint_page(tmp_path, monkeypatch, text)
    assert findings["style:long-sentence"] == 1, examples
    assert len(examples["style:long-sentence"]) == 1


def test_a_short_sentence_is_not_reported(tmp_path, monkeypatch):
    text = "# Page\n\nA short sentence is not over the ceiling, even when it wraps.\n"
    findings, _ = lint_page(tmp_path, monkeypatch, text)
    assert "style:long-sentence" not in findings


def test_a_table_cell_is_not_a_sentence(tmp_path, monkeypatch):
    row = "| " + " ".join(["word"] * 40) + " |"
    text = f"# Page\n\n| column | other |\n|---|---|\n{row}\n"
    findings, _ = lint_page(tmp_path, monkeypatch, text)
    assert "style:long-sentence" not in findings


def test_a_list_item_is_not_a_sentence(tmp_path, monkeypatch):
    text = f"# Page\n\n- {wrapped(LONG_SENTENCE)}\n"
    findings, _ = lint_page(tmp_path, monkeypatch, text)
    assert "style:long-sentence" not in findings


def test_the_debt_is_the_books_not_the_pages(tmp_path, monkeypatch):
    """Two long sentences on two pages, one unit of debt: one finding."""
    (tmp_path / "curriculum.yaml").write_text("chapters: []\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    for name in ("one.md", "two.md"):
        (docs / name).write_text(f"# Page\n\n{wrapped(LONG_SENTENCE)}\n", encoding="utf-8")

    monkeypatch.setitem(lint.SENTENCE_DEBT, "fixture", 1)
    findings: Counter = Counter()
    examples: dict[str, list[str]] = {}
    lint.lint(_fixture_book(tmp_path), fix=False, findings=findings, examples=examples)
    assert findings["style:long-sentence"] == 1, examples

    monkeypatch.setitem(lint.SENTENCE_DEBT, "fixture", 0)
    findings = Counter()
    examples = {}
    lint.lint(_fixture_book(tmp_path), fix=False, findings=findings, examples=examples)
    assert findings["style:long-sentence"] == 2, examples


def test_front_matter_is_not_a_sentence(tmp_path, monkeypatch):
    """A description is data for the engine, not prose for the reader."""
    text = (
        "---\n"
        f"description: {LONG_SENTENCE}\n"
        "---\n\n"
        "# Page\n\n"
        "A short sentence.\n"
    )
    findings, _ = lint_page(tmp_path, monkeypatch, text)
    assert "style:long-sentence" not in findings




def test_a_list_after_prose_with_no_blank_line_is_reported():
    """The source reads as a list; the built page shows three hyphens in a sentence.

    `The difficulty is:` followed straight by `- which ...` is one paragraph to
    the Markdown parser, so the reader never sees a list.
    """
    text = "The difficulty is:\n- which solution you land in;\n- whether it converges.\n"
    assert lint.lists_without_a_blank_line(text) == [2]


def test_a_list_after_a_blank_line_is_not_reported():
    text = "The difficulty is:\n\n- which solution you land in;\n- whether it converges.\n"
    assert lint.lists_without_a_blank_line(text) == []


def test_a_list_that_continues_through_its_own_items_is_not_reported():
    """`2.` after an indented continuation is the same list, not a new block."""
    text = "1. A prism has triangular ends. How many faces does it\n   have?\n2. A cuboid measures 3 cm by 4 cm.\n"
    assert lint.lists_without_a_blank_line(text) == []


def test_a_list_after_a_heading_or_a_fence_is_not_reported():
    assert lint.lists_without_a_blank_line("## Steps\n- one\n- two\n") == []
    assert lint.lists_without_a_blank_line("```text\nx\n```\n- one\n") == []


def test_front_matter_lists_are_not_prose_lists():
    text = "---\ntitle: A page\nrefs:\n- A23\n---\n\nBody.\n"
    assert lint.lists_without_a_blank_line(text) == []


def test_display_maths_continuation_lines_are_not_list_items():
    """A wrapped equation's `+` and `-` lines are arithmetic, not bullets.

    `$$` … `$$` is one maths block. Its continuation lines start with the operator
    that carried over, and a false finding there would spend the book's `LIST_DEBT`
    budget, the allowance real defects hide in.
    """
    text = (
        "Substitute into the expansion:\n\n$$\n(x/4) = 2\\left[1 + \\frac{1}{2}(x/4)\n"
        "- \\frac{1}{8}(x/4)^2\n+ \\frac{1}{16}(x/4)^3\\right]\n$$\n"
    )
    assert lint.lists_without_a_blank_line(text) == []


def test_a_list_after_a_display_maths_block_still_needs_its_blank_line():
    """Skipping maths must not swallow the line that follows it."""
    text = "The steps are:\n\n$$\nx = 1\n$$\n- the first correction\n"
    assert lint.lists_without_a_blank_line(text) == [6]


def test_a_display_equation_that_shares_a_paragraph_is_reported():
    """A display equation needs a blank line before it.

    `$$…$$` is a block, so it starts a paragraph. Without a blank line the maths hook
    leaves the delimiters in the sentence, and the reader sees a dollar, the equation
    set on the line, and a dollar.
    """
    assert lint.display_maths_without_a_blank_line("The rule is:\n$$a = b$$\n") == [2]
    assert lint.display_maths_without_a_blank_line("The rule is:\n\n$$a = b$$\n\nfine.\n") == []
    assert lint.display_maths_without_a_blank_line("$$a = b$$\nfrom it.\n") == [2]


def test_the_display_maths_rule_reads_a_multi_line_block_and_a_quote():
    """A block opened with `$$` alone is not a whole equation, and `>` is a container.

    Reading "starts and ends with `$$`" would report every line of every multi-line
    block, and stripping a quote marker leaves the space that followed it, which would
    read as indentation.
    """
    multi = "Text.\n\n$$\na = b\n$$\n\nAfter.\n"
    assert lint.display_maths_without_a_blank_line(multi) == []
    quoted = "> **A rule.**\n>\n> $$a = b$$\n"
    assert lint.display_maths_without_a_blank_line(quoted) == []
    quoted_joined = "> **A rule.** $$a = b$$\n"
    assert lint.display_maths_without_a_blank_line(quoted_joined) == [1]
    indented = "Text.\n\n  $$a = b$$\n"
    assert lint.display_maths_without_a_blank_line(indented) == [3]


def test_a_section_page_is_held_to_twenty_five_words():
    """The house register is 15–20 words, and a section is where the work is.

    The section page has its own ceiling and its own debt, tighter than the
    collection's, so the two rules ratchet separately.
    """
    section = "/Chapter 1/Section 1.1/Walkthrough/index.md"
    other = "/Chapter 1/Review/index.md"
    long_sentence = "one " * 26 + "end."
    assert list(lint.long_sentences(long_sentence, lint.SECTION_CEILING))
    assert not list(lint.long_sentences(long_sentence, lint.SENTENCE_CEILING))
    assert lint.SECTION_PAGE.search(section)
    assert not lint.SECTION_PAGE.search(other)


def test_the_sentence_splitter_does_not_split_a_reference_or_a_link():
    """A period inside `§1.6`, a decimal or a URL is not the end of a sentence.

    A naive splitter would manufacture sentences that are not in the prose — "6]'s
    agreement is the one this model can state" — and measure fragments against the
    ceiling.
    """
    text = "See [§1.6](../x/) and 1.5 mm, e.g. the pin. A link [label](https://a.b/c) ends it."
    assert [s.strip() for s in lint._sentences(text)] == [
        "See [§1.6](../x/) and 1.5 mm, e.g. the pin.",
        "A link [label](https://a.b/c) ends it.",
    ]


@pytest.mark.parametrize(
    "text",
    [
        "---\ntitle: A page\nscaffold: x\n---\n\n# Page\n",
        '# Page\n\nA <span class="text-center">word</span> here.\n',
        "# Page\n\n```\ncan't color center\n```\n",
        "# Page\n\nRun `don't` and $\\color{red}$ and [this](./color.md).\n",
    ],
)
def test_the_fixer_leaves_front_matter_markup_code_and_maths_alone(text):
    assert lint.fix_text(text) == text


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("This is tier H.", "This is Higher only."),
        ("This is tier F.", "This is Foundation and Higher."),
        ("Can't stop.", "Cannot stop."),
        ("We don’t stop.", "We do not stop."),
        ("Color the Center.", "Colour the Centre."),
        ("The Scaffold helps.", "The  helps."),
        ("A DfE ref here.", "A  here."),
    ],
)
def test_the_fixer_rewrites_prose_keeping_its_case(before, after):
    assert lint.fix_text(f"# Page\n\n{before}\n") == f"# Page\n\n{after}\n"


def test_a_curly_apostrophe_contraction_is_reported(tmp_path, monkeypatch):
    findings, _ = lint_page(tmp_path, monkeypatch, "# Page\n\nWe don’t stop.\n")
    assert findings["voice:contraction"] == 1


@pytest.mark.parametrize(("page_tier", "reported"), [("H", False), ("F", True), (None, True)])
def test_a_page_tier_must_match_its_curriculum_section(tmp_path, page_tier, reported):
    """The nav filters on the curriculum, so a page's own ``tier:`` must not disagree."""
    (tmp_path / "curriculum.yaml").write_text(
        "chapters:\n  - id: 1\n    title: One\n    sections:\n"
        "      - id: '1.1'\n        title: A\n        tier: H\n",
        encoding="utf-8",
    )
    page = tmp_path / "docs" / "Chapter 1" / "Section 1.1" / "Learn" / "index.md"
    page.parent.mkdir(parents=True)
    tier_line = f"tier: {page_tier}\n" if page_tier else ""
    page.write_text(f"---\ntitle: A\n{tier_line}---\n\n# A\n", encoding="utf-8")
    findings: Counter = Counter()
    lint.lint(_fixture_book(tmp_path), fix=False, findings=findings, examples={})
    assert bool(findings["structure:tier-disagrees-with-curriculum"]) is reported
