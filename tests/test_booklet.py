"""Booklet data: inline maths in notes, and the strand grouping the widget reads."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from textbook import booklet

BASE = """
meta:
  title: Test
  provenance: {board: Test}
  boards: {board: {name: Board, code: T}}
  groups: {given: Given}
@@META@@
sections:
@@SECTIONS@@
"""


def write(tmp_path: Path, sections: str, extra_meta: str = "") -> Path:
    path = tmp_path / "booklet.yaml"
    meta = textwrap.indent(textwrap.dedent(extra_meta), "  ")
    text = BASE.replace("@@META@@", meta).replace("@@SECTIONS@@", textwrap.dedent(sections))
    path.write_text(text, encoding="utf-8")
    return path


SECTION = """
  - id: motion
    title: Motion
    @@STRAND@@
    items:
      - id: speed
        name: Speed
        latex: v = \\frac{s}{t}
        note: @@NOTE@@
        provision: {board: given}
"""


def section(strand: str = "", note: str = "Distance over time.") -> str:
    return SECTION.replace("@@STRAND@@", strand).replace("@@NOTE@@", note)


def test_inline_maths_in_a_note_is_rendered_and_text_is_escaped(tmp_path):
    data = booklet.build(write(tmp_path, section(note="'Use $s$ and $t$ when a < b.'")))
    html = data["sections"][0]["items"][0]["note_html"]
    assert html.count("<math") == 2
    assert "a &lt; b." in html
    assert "$" not in html


def test_a_note_without_maths_has_no_rendered_copy(tmp_path):
    data = booklet.build(write(tmp_path, section()))
    assert "note_html" not in data["sections"][0]["items"][0]


def test_a_note_with_invalid_maths_fails_the_build(tmp_path):
    with pytest.raises(SystemExit):
        booklet.build(write(tmp_path, section(note=r"'Bad $\notacommand{$ here.'")))


def test_strands_group_sections(tmp_path):
    path = write(
        tmp_path,
        section(strand="strand: mech"),
        extra_meta="strands: [{id: mech, title: Mechanics}]",
    )
    assert booklet.build(path)["meta"]["strands"][0]["title"] == "Mechanics"


@pytest.mark.parametrize(
    "strand, extra_meta",
    [
        ("", "strands: [{id: mech, title: Mechanics}]"),
        ("strand: heat", "strands: [{id: mech, title: Mechanics}]"),
        ("strand: mech", "strands: [{id: mech, title: A}, {id: heat, title: B}]"),
        ("strand: mech", "strands: [{id: mech, title: A}, {id: mech, title: B}]"),
        ("strand: mech", ""),
    ],
    ids=["missing", "unknown", "unused", "duplicate", "no-strand-list"],
)
def test_strand_mistakes_fail_the_build(tmp_path, strand, extra_meta):
    with pytest.raises(SystemExit):
        booklet.build(write(tmp_path, section(strand=strand), extra_meta=extra_meta))
