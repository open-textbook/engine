"""Theme bundles: the engine's, a site's own, and the menu a collection offers."""

from __future__ import annotations

from pathlib import Path

import pytest

from textbook import themes
from textbook.book import validate_collection
from textbook.roots import engine_root

ENGINE_IDS = sorted(path.stem for path in (engine_root() / "themes").glob("*.yaml"))


def site(tmp_path: Path, collection: str, bundles: dict[str, str] | None = None) -> Path:
    root = tmp_path / "site"
    (root / "themes").mkdir(parents=True)
    (root / "collection.yaml").write_text(
        "title: Probe\nbase_url: https://probe.example/\n" + collection, encoding="utf-8"
    )
    source = (engine_root() / "themes" / "harbour.yaml").read_text(encoding="utf-8")
    for bundle_id, title in (bundles or {}).items():
        text = source.replace("id: harbour", f"id: {bundle_id}").replace(
            "title: Harbour", f"title: {title}"
        )
        (root / "themes" / f"{bundle_id}.yaml").write_text(text, encoding="utf-8")
    return root


def ids(bundles: list[themes.Bundle]) -> list[str]:
    return [bundle.id for bundle in bundles]


def test_a_site_bundle_joins_the_engine_bundles(tmp_path):
    root = site(tmp_path, "", {"house": "House"})

    assert ids(themes.discover_bundles(root)) == sorted([*ENGINE_IDS, "house"])


def test_a_site_bundle_replaces_the_engine_bundle_with_its_id(tmp_path):
    root = site(tmp_path, "", {"harbour": "Site harbour"})

    replaced = themes.bundle_by_id("harbour", root)

    assert replaced.title == "Site harbour"
    assert replaced.source.is_relative_to(root)
    assert ids(themes.discover_bundles(root)).count("harbour") == 1


def test_a_listed_order_comes_first_and_the_rest_follow(tmp_path):
    root = site(tmp_path, "themes: [house, editorial]\n", {"house": "House"})

    offered = ids(themes.ordered_bundles(root))

    assert offered[:2] == ["house", "editorial"]
    assert sorted(offered) == sorted([*ENGINE_IDS, "house"])


def test_an_exclusive_list_offers_only_the_listed_bundles(tmp_path):
    root = site(
        tmp_path,
        "themes: [house, editorial]\nthemes_exclusive: true\n",
        {"house": "House"},
    )

    assert ids(themes.ordered_bundles(root)) == ["house", "editorial"]
    assert themes.default_bundle(root).id == "house"


def test_an_exclusive_list_refuses_an_unknown_bundle(tmp_path):
    root = site(tmp_path, "themes: [house, nowhere]\nthemes_exclusive: true\n", {"house": "House"})

    with pytest.raises(KeyError, match="nowhere"):
        themes.ordered_bundles(root)


def test_the_default_must_be_on_offer(tmp_path):
    root = site(
        tmp_path,
        "themes: [editorial]\nthemes_exclusive: true\ndefault_theme: harbour\n",
    )

    with pytest.raises(KeyError, match="harbour"):
        themes.default_bundle(root)


@pytest.mark.parametrize(
    ("collection", "message"),
    [
        ({"themes_exclusive": "yes", "themes": ["clean"]}, "true or false"),
        ({"themes_exclusive": True}, "non-empty `themes`"),
    ],
)
def test_an_exclusive_flag_is_validated(tmp_path, collection, message):
    with pytest.raises(ValueError, match=message):
        validate_collection(collection, tmp_path)


def test_a_site_bundle_meets_the_same_contrast_rules(tmp_path):
    root = site(tmp_path, "", {"house": "House"})
    path = root / "themes" / "house.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace('ink: "#23303a"', 'ink: "#e9eef0"', 1),
        encoding="utf-8",
    )

    house = themes.bundle_by_id("house", root)

    assert themes.contrast_problems(house, "light", None)
