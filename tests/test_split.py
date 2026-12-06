"""The split interface: root discovery, the asset overlay and external references.

These are the parts the monorepo used to supply implicitly. Each is exercised on a
temporary site, so the test does not depend on which books a checkout happens to
contain.
"""

from __future__ import annotations

import textwrap

import pytest

from textbook import assets, book as books, classmap, proofs, roots


@pytest.fixture(autouse=True)
def _clean_root():
    def clear():
        roots.reset_root()
        books.load_book.cache_clear()
        books._collection_at.cache_clear()
        books._qualification_order.cache_clear()

    clear()
    yield
    clear()


def site(tmp_path, body: str = "") -> "object":
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "collection.yaml").write_text(body or "title: Probe\n", encoding="utf-8")
    return tmp_path


def test_an_explicit_root_wins(tmp_path, monkeypatch):
    first = site(tmp_path / "first")
    second = site(tmp_path / "second")
    monkeypatch.setenv("TEXTBOOK_ROOT", str(first))
    roots.set_root(second)
    assert roots.root() == second
    assert books.repo_root() == second


def test_textbook_root_is_used_without_an_argument(tmp_path, monkeypatch):
    target = site(tmp_path / "site")
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))
    assert roots.root() == target


def test_collection_yaml_is_found_upwards(tmp_path, monkeypatch):
    target = site(tmp_path / "site")
    deep = target / "books" / "a-book" / "docs"
    deep.mkdir(parents=True)
    monkeypatch.delenv("TEXTBOOK_ROOT", raising=False)
    monkeypatch.chdir(deep)
    assert roots.root() == target


def test_no_site_root_is_an_error(tmp_path, monkeypatch):
    monkeypatch.delenv("TEXTBOOK_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(roots.RootNotFound, match="no site root"):
        roots.root()


def test_a_site_asset_overrides_the_engine_and_the_engine_fills_the_rest(
    tmp_path, monkeypatch
):
    engine = tmp_path / "engine"
    (engine / "assets" / "figures").mkdir(parents=True)
    (engine / "assets" / "figures" / "kit.js").write_text("engine kit\n")
    (engine / "assets" / "stylesheets").mkdir()
    (engine / "assets" / "stylesheets" / "extra.css").write_text("engine\n")
    target = site(tmp_path / "site")
    (target / "assets" / "stylesheets").mkdir(parents=True)
    (target / "assets" / "stylesheets" / "extra.css").write_text("site\n")
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))
    monkeypatch.setenv("TEXTBOOK_ENGINE_ROOT", str(engine))

    assert assets.resolve("assets/figures/kit.js").read_text() == "engine kit\n"
    assert assets.resolve("assets/stylesheets/extra.css").read_text() == "site\n"
    assert assets.directories("assets/stylesheets") == [
        engine / "assets" / "stylesheets",
        target / "assets" / "stylesheets",
    ]


def test_external_proofs_resolve_from_a_local_manifest(tmp_path, monkeypatch):
    target = site(
        tmp_path / "site",
        textwrap.dedent(
            """\
            title: Probe
            external_refs:
              proofs:
                base_url: https://maths.example/proofs/
                manifest: proofs.yaml
              classes:
                base_url: https://maths.example/numerical-methods/
            """
        ),
    )
    (target / "proofs.yaml").write_text(
        textwrap.dedent(
            """\
            proofs:
              - id: pythagoras
                title: Pythagoras
                qualifications: [A-level]
            """
        ),
        encoding="utf-8",
    )
    (target / "books").mkdir()
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))

    entries = proofs.entries()
    assert entries["pythagoras"]["url"] == "https://maths.example/proofs/pythagoras/"
    assert entries["pythagoras"]["title"] == "Pythagoras"
    assert proofs.base_url() == "https://maths.example/proofs"


def test_external_classes_link_by_slug_when_no_local_map_exists(tmp_path, monkeypatch):
    target = site(
        tmp_path / "site",
        textwrap.dedent(
            """\
            title: Probe
            external_refs:
              classes:
                base_url: https://maths.example/numerical-methods/
            """
        ),
    )
    (target / "books").mkdir()
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))

    entry = classmap.resolve("linear-system")
    assert entry is not None
    assert entry["url"] == "https://maths.example/numerical-methods/linear-system/"
    assert entry["title"] == "Linear System"


def test_a_site_without_external_refs_keeps_the_defaults(tmp_path, monkeypatch):
    target = site(tmp_path / "site")
    (target / "books").mkdir()
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))

    assert proofs.base_url() == "/proofs"
    assert classmap.base_url() == "/numerical-methods"
    assert classmap.resolve("linear-system") is None
