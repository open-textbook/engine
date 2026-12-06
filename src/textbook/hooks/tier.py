"""Build one source into a single tier.

A book declares an **ordered** tier axis in `book.yaml` and each profile declares
which level it builds:

```yaml
tier_axis:            # lowest level first
  F: Foundation and Higher
  H: Higher only
profiles:
  - id: foundation
    tier_filter: F    # this reader studies the F content only
```

A section carries `tier: H` in `curriculum.yaml`, which filters the nav; a page's
own `tier:` must agree with it (`lint`). A range inside a page is wrapped in
`<!-- tier:h -->…<!-- /tier:h -->`, and that range is what this hook strips.

A build includes every level **at or below its own**, because content at a lower
level is studied by every reader above it. So a `F` build drops `H` pages and strips
`<!-- tier:h -->` ranges; an `H` build keeps everything. A book with no tier axis —
A-level, the proof book — declares `tier_filter: all`, and every page ships.

Three levels work the same way and need no special case. Leaving Certificate
Mathematics is Foundation, Ordinary and Higher, tagged `F`, `O` and `H`; the
Foundation build keeps `F`, the Ordinary build keeps `F` and `O`, and the Higher
build keeps all three.

Repo-owned; no plugin. See AGENTS.md (tier conventions).
"""

from __future__ import annotations

import re

from .. import config as cfg

BLOCK = re.compile(r"<!--\s*tier:(\w+)\s*-->(.*?)<!--\s*/tier:\1\s*-->", re.S | re.I)
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
CHAPTER_DIR = re.compile(r"(?:^|/)Chapter ([^/]+)/")


def tier_filter(config) -> str:
    """The build's tier level, from the profile's declared ``tier_filter``.

    Not the profile id. A book names its lower-tier profile `foundation` in
    England and `ordinary` in Ireland, so keying behaviour on the literal id is the
    same fact written twice. `Book.tier_filter_for` is the one place that resolves
    it, so this hook and the pipeline's nav filter cannot disagree.
    """
    return cfg.book(config).tier_filter_for(cfg.profile(config))


def included_tiers(config) -> frozenset[str]:
    """The tier codes this build ships."""
    book = cfg.book(config)
    return book.tiers_included(tier_filter(config))


def strip_excluded_blocks(markdown: str, included: frozenset[str]) -> str:
    """Remove every tier-tagged range this build does not include.

    A range is named by its code, so a three-level book writes `<!-- tier:o -->` for
    content the Foundation reader does not study and `<!-- tier:h -->` for the rest.
    A marker whose code the book does not declare is left alone rather than stripped
    — that is a typo, and `lint` reports it.
    """

    def repl(match: re.Match[str]) -> str:
        code = match.group(1).upper()
        return match.group(0) if code in included else ""

    return BLOCK.sub(repl, markdown)


def strip_excluded_links(
    markdown: str,
    book,
    excluded: set[str],
    excluded_chapters: set[str] | None = None,
) -> str:
    """Unlink links to section or chapter pages this build does not write.

    Otherwise those links dangle, and the link check fails on a page the author
    could not have known to remove. Only the link text survives, so the sentence
    still reads.
    """
    chapters = excluded_chapters or set()

    def repl(match: re.Match[str]) -> str:
        text, target = match.group(1), match.group(2)
        chapter = CHAPTER_DIR.search(target)
        if chapter and chapter.group(1) in chapters:
            return text
        ids = re.findall(r"Section (\d+\.\d+)", target)
        if ids and all(i in excluded for i in ids):
            return text
        return match.group(0)

    return LINK.sub(repl, markdown)


def on_page_markdown(markdown, page, config):
    book = cfg.book(config)
    included = included_tiers(config)
    if included == frozenset(book.tier_codes):
        return markdown
    return strip_excluded_links(
        strip_excluded_blocks(markdown, included),
        book,
        set(book.sections_above(tier_filter(config))),
        set(book.chapters_above(tier_filter(config))),
    )
