"""A site whose only book is a technical reference builds cleanly.

No qualification, no curriculum, no problem bank, no tiers, a `map.yaml` grouped
into parts, and `imprint: false`. The site is built in a temporary directory by the
same module CLIs the action runs, so nothing here depends on the site the suite
runs against.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from textbook import book as books, portal, roots, scaffold, vendor


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


@pytest.fixture
def site(tmp_path: Path) -> Path:
    root = tmp_path / "site"
    write(root, "collection.yaml", """\
        title: Platform Guide
        description: A guided tour of a platform.
        base_url: http://localhost:8080/
        default_theme: editorial
        themes: [editorial, clean]
        imprint: false
        short_name: Guide
        search_placeholder: Tenancy, render
        sources_root: ../sources
        adr_dir: decisions
        """)
    write(root, "books/guide/book.yaml", """\
        id: guide
        title: Platform Guide
        subject: Kubernetes platform
        description: The cluster, tenancy and delivery layers.
        profiles:
          - id: all
            name: Read
            tier_filter: all
            default: true
        tier_axis: {}
        oracles: []
        theme: {}
        lint_allow: [voice:contraction]
        curriculum: map.yaml
        """)
    write(root, "books/guide/map.yaml", """\
        meta:
          what_it_is: A guide to a platform.
        chapters: []
        pages:
          - title: Start here
            path: index.md
          - part: The cluster
            pages:
              - title: Sites
                path: cluster/sites.md
              - title: Environments
                path: cluster/environments.md
          - title: Glossary
            path: glossary.md
        """)
    write(root, "books/guide/docs/index.md", """\
        ---
        title: Start here
        ---

        # Start here

        :::steps A change
        ::step Merge
        - first
        ::step Render
        Rendered.
        :::

        ## Questions you'll have

        :::faq
        ?? Why?
        Because.
        :::
        """)
    write(root, "books/guide/docs/cluster/sites.md", """\
        ---
        title: Sites
        ---

        # Sites

        :::why Why sites?
        Because.
        :::adr 0001
        :::

        ```mermaid
        flowchart LR
          A --> B
        ```
        """)
    write(root, "books/guide/docs/cluster/environments.md", """\
        ---
        title: Environments
        ---

        # Environments

        See [sites](sites.md), [the start](../index.md) and [words](../glossary.md#top).

        :::source repo/values.yaml from="image:" to="tag:"
        """)
    write(root, "books/guide/docs/glossary.md", "# Glossary\n\n<a id=\"top\"></a>Words.\n")
    write(root, "decisions/0001-sites-repeat.md", "# Sites repeat\n")
    write(tmp_path, "sources/repo/values.yaml", "image:\n  repository: example/app\n  tag: '1'\n")
    return root


def run(module: str, root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", f"textbook.{module}", "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def at(site: Path):
    roots.set_root(site)
    books.load_book.cache_clear()
    books._collection_at.cache_clear()
    books._qualification_order.cache_clear()
    books._curriculum.cache_clear()
    portal.root.cache_clear()
    yield site
    roots.reset_root()
    books.load_book.cache_clear()
    books._collection_at.cache_clear()
    books._qualification_order.cache_clear()
    books._curriculum.cache_clear()
    portal.root.cache_clear()


def test_parts_group_the_sidebar_and_flatten_the_reading_order(at):
    book = books.book_by_id("guide")
    assert [page["path"] for page in book.pages] == [
        "index.md", "cluster/sites.md", "cluster/environments.md", "glossary.md",
    ]
    nav = scaffold.build_nav_list([], [], pages=book.page_entries)
    assert nav[0] == {"Start here": "index.md"}
    assert nav[1] == {"The cluster": [{"Sites": "cluster/sites.md"}, {"Environments": "cluster/environments.md"}]}
    assert nav[-1] == {scaffold.COLOPHON_TITLE: scaffold.COLOPHON_FILE}


def test_a_part_without_pages_is_an_error(at):
    write(at, "books/guide/map.yaml", "chapters: []\npages:\n  - part: Empty\n    pages: []\n")
    books._curriculum.cache_clear()
    with pytest.raises(ValueError, match="non-empty `pages`"):
        books.book_by_id("guide").page_entries


def test_the_colophon_and_landing_page_carry_no_imprint_or_curriculum(at):
    about = scaffold.colophon_page(books.book_by_id("guide"))
    landing = portal.render()
    for text in (about, landing):
        for word in ("Open.Textbook", "Leon", "awarding", "curriculum", "/terms/", "Practise"):
            assert word not in text
    assert "A guide to a platform." in about
    assert "2 pages" not in landing and "4 pages" in landing
    assert 'placeholder="Tenancy, render"' in landing
    assert portal.root_page_slugs() == ()


def test_the_whole_chain_builds_it_cleanly(site):
    for step in ("scaffold",):
        assert run(step, site).returncode == 0
    assert not (site / "books/guide/CURRICULUM-MAP.md").exists()
    assert not (site / "books/guide/problems").exists()
    built = run("pipeline", site, "--book", "guide")
    if vendor.mermaid_runtime() is None:
        assert "Mermaid runtime is not installed" in built.stdout
        return
    assert built.returncode == 0, built.stdout + built.stderr
    out = site / "site/guide"
    assert (out / "assets/docs/mermaid.tiny.js").is_file()
    assert (out / "assets/docs/docs.js").is_file()
    sites = (out / "cluster/sites/index.html").read_text(encoding="utf-8")
    assert "ADR-0001" in sites and "Sites repeat" in sites
    assert "<details open><summary>The cluster</summary>" in sites
    assert '<link rel="next" href="../../cluster/environments/">' in sites
    environments = (out / "cluster/environments/index.html").read_text(encoding="utf-8")
    assert '<a href="../sites/">sites</a>' in environments
    assert '<a href="../../">the start</a>' in environments
    assert '<a href="../../glossary/#top">words</a>' in environments
    glossary = (out / "glossary/index.html").read_text(encoding="utf-8")
    assert "<title>Glossary — Platform Guide</title>" in glossary
    assert '<span class="pager__title">Glossary</span>' in (out / "cluster/environments/index.html").read_text(encoding="utf-8")
    assert run("portal", site).returncode == 0
    assert not (site / "site/terms").exists()
    assert run("verify", site).returncode == 0
    lint = run("lint", site)
    assert lint.returncode == 0, lint.stdout
