"""The landing page's linked sites: `collection.yaml → books` entries become cards
that link out, are escaped, and fail the build when malformed.

Each case builds a temporary site, so it does not depend on the site the suite
runs against.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import textwrap
from html.parser import HTMLParser
from pathlib import Path

import pytest

from textbook import book as books, portal, roots

FIXTURE_SITE = Path(__file__).resolve().parent / "fixtures" / "site"

SITES = textwrap.dedent(
    """\
    books:
      - id: ie
        title: Irish curriculum
        base_url: https://ie.open-textbook.org/
      - id: uk
        title: UK curriculum
        base_url: https://uk.open-textbook.org/
      - id: maths
        title: Maths, proofs and methods
        base_url: https://maths.open-textbook.org/
    """
)


@pytest.fixture(autouse=True)
def _clean_root():
    def clear():
        roots.reset_root()
        portal.root.cache_clear()
        books.load_book.cache_clear()
        books._collection_at.cache_clear()
        books._qualification_order.cache_clear()

    clear()
    yield
    clear()


class Links(HTMLParser):
    """Every card title link and every other link, as (href, text)."""

    def __init__(self) -> None:
        super().__init__()
        self.cards: list[tuple[str, str]] = []
        self.links: list[str] = []
        self.band_ids: list[str] = []
        self._in_title = False
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "section" and "band" in (attributes.get("class") or "").split():
            self.band_ids.append(attributes.get("id") or "")
        if tag == "h3" and attributes.get("class") == "card__title":
            self._in_title = True
        if tag == "a":
            self.links.append(attributes.get("href") or "")
            if self._in_title:
                self._href = attributes.get("href")
                self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.cards.append((self._href, "".join(self._text)))
            self._href = None
        if tag == "h3":
            self._in_title = False


def parse(page: str) -> Links:
    parser = Links()
    parser.feed(page)
    return parser


def bookless_site(tmp_path: Path, monkeypatch, extra: str = SITES) -> Path:
    target = tmp_path / "site"
    (target / "books").mkdir(parents=True)
    (target / "collection.yaml").write_text(
        "title: Probe\nbase_url: https://probe.example/\n" + extra, encoding="utf-8"
    )
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))
    return target


def test_each_entry_is_a_card_linking_its_base_url(tmp_path, monkeypatch):
    bookless_site(tmp_path, monkeypatch)
    page = parse(portal.render())

    assert page.cards == [
        ("https://ie.open-textbook.org/", "Irish curriculum"),
        ("https://uk.open-textbook.org/", "UK curriculum"),
        ("https://maths.open-textbook.org/", "Maths, proofs and methods"),
    ]
    assert page.band_ids == ["band-sites"]
    assert {"/terms/", "/acknowledgements/"} <= set(page.links)


def test_the_card_uses_the_house_card_markup(tmp_path, monkeypatch):
    bookless_site(tmp_path, monkeypatch)
    page = portal.render()

    assert '<div class="band__grid">' in page
    assert '<span class="card__kicker">ie.open-textbook.org</span>' in page
    assert "Open.Textbook · 3 sites" in page


def test_entries_are_escaped(tmp_path, monkeypatch):
    bookless_site(
        tmp_path,
        monkeypatch,
        textwrap.dedent(
            """\
            books:
              - id: odd
                title: "<script>alert(1)</script> & co"
                base_url: 'https://odd.example/?a=1&b="2"><img/src=x>'
            """
        ),
    )
    page = portal.render()

    assert "<script>alert(1)</script>" not in page
    assert "<img/src=x>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; co" in page
    assert parse(page).cards == [
        ('https://odd.example/?a=1&b="2"><img/src=x>', "<script>alert(1)</script> & co")
    ]


def test_a_description_is_the_card_body(tmp_path, monkeypatch):
    bookless_site(
        tmp_path,
        monkeypatch,
        textwrap.dedent(
            """\
            books:
              - id: ie
                title: Irish curriculum
                base_url: https://ie.open-textbook.org/
                description: "  Junior Cycle & Leaving Certificate <maths>  "
              - id: uk
                title: UK curriculum
                base_url: https://uk.open-textbook.org/
            """
        ),
    )
    page = portal.render()
    ie_card, uk_card = page.split('<article class="card">')[1:3]

    assert '<p class="card__body">Junior Cycle &amp; Leaving Certificate &lt;maths&gt;</p>' in ie_card
    assert "card__body" not in uk_card.split("</article>")[0]


@pytest.mark.parametrize(
    ("entries", "message"),
    [
        ("books: {ie: https://ie.example/}", r"`books` must be a list"),
        ("books:", r"`books` must be a list"),
        ("books: [https://ie.example/]", r"books entry 1 must be a mapping"),
        ("books: [{id: ie, base_url: 'https://ie.example/'}]", r"missing \['title'\]"),
        ("books: [{id: ie, title: '  ', base_url: 'https://ie.example/'}]", r"missing \['title'\]"),
        ("books: [{id: ie, title: Ireland}]", r"missing \['base_url'\]"),
        ("books: [{title: Ireland, base_url: 'https://ie.example/'}]", r"missing \['id'\]"),
        (
            "books: [{id: ie, title: Ireland, base_url: 'https://ie.example/', blurb: x}]",
            r"unknown \['blurb'\]",
        ),
        (
            "books: [{id: ie, title: Ireland, base_url: 'https://ie.example/', description: ''}]",
            r"description must be one non-empty line",
        ),
        (
            "books: [{id: ie, title: Ireland, base_url: 'https://ie.example/', description: '  '}]",
            r"description must be one non-empty line",
        ),
        (
            "books: [{id: ie, title: Ireland, base_url: 'https://ie.example/', "
            "description: \"one\\ntwo\"}]",
            r"description must be one non-empty line",
        ),
        (
            "books: [{id: ie, title: Ireland, base_url: 'https://ie.example/', description: [x]}]",
            r"description must be one non-empty line",
        ),
        ("books: [{id: Ie, title: Ireland, base_url: 'https://ie.example/'}]", r"lowercase"),
        ("books: [{id: ie, title: Ireland, base_url: 'http://ie.example/'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: '/ie/'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: 'ie.example'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: 'javascript:alert(1)'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: 'https:///ie/'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: 'https://a b.example/'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: 'https://u:p@ie.example/'}]", r"https://"),
        ("books: [{id: ie, title: Ireland, base_url: 'https://[::1/'}]", r"https://"),
        (
            "books:\n"
            "  - {id: ie, title: Ireland, base_url: 'https://ie.example/'}\n"
            "  - {id: ie, title: Again, base_url: 'https://again.example/'}",
            r"books entry 2: id 'ie' is listed twice",
        ),
        (
            "qualifications: [{id: Sites}]\n"
            "books: [{id: ie, title: Ireland, base_url: 'https://ie.example/'}]",
            r"takes band-sites",
        ),
    ],
)
def test_a_malformed_entry_fails(tmp_path, monkeypatch, entries, message):
    bookless_site(tmp_path, monkeypatch, entries + "\n")
    with pytest.raises(ValueError, match=message):
        books.load_collection()


def test_a_malformed_entry_fails_the_portal_build(tmp_path, monkeypatch):
    target = bookless_site(
        tmp_path, monkeypatch, "books: [{id: ie, base_url: 'https://ie.example/'}]\n"
    )
    finished = subprocess.run(
        [sys.executable, "-m", "textbook.portal", "--root", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert finished.returncode != 0
    assert "collection.yaml: books entry 1: missing ['title']" in finished.stderr
    assert not (target / "site" / "index.html").exists()


def test_local_books_and_linked_sites_both_render(tmp_path, monkeypatch):
    target = tmp_path / "site"
    shutil.copytree(FIXTURE_SITE, target)
    collection = target / "collection.yaml"
    collection.write_text(collection.read_text(encoding="utf-8") + SITES, encoding="utf-8")
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))
    local = books.discover_books()
    assert local, "the fixture site has no books"

    page = parse(portal.render())

    hrefs = [href for href, _ in page.cards]
    for book in local:
        assert f"{book.deploy_path(book.default_profile.id)}/" in hrefs
    assert hrefs[-3:] == [
        "https://ie.open-textbook.org/",
        "https://uk.open-textbook.org/",
        "https://maths.open-textbook.org/",
    ]
    assert page.band_ids[-1] == "band-sites"
    assert len(page.band_ids) > 1


def test_a_site_without_entries_renders_no_sites_band(tmp_path, monkeypatch):
    target = tmp_path / "site"
    shutil.copytree(FIXTURE_SITE, target)
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))

    page = portal.render()

    assert "band-sites" not in page
    assert books.external_books() == []


def test_a_bookless_site_writes_no_empty_sitemap(tmp_path, monkeypatch):
    target = bookless_site(tmp_path, monkeypatch)
    stale = target / "site" / "sitemap.xml"
    stale.parent.mkdir(parents=True)
    stale.write_text("stale", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["textbook.portal"])

    assert portal.main() == 0

    assert not stale.exists()
    robots = (target / "site" / "robots.txt").read_text(encoding="utf-8")
    assert robots == "User-agent: *\nAllow: /\n"
    links = parse((target / "site" / "index.html").read_text(encoding="utf-8"))
    assert [href for href, _ in links.cards] == [
        "https://ie.open-textbook.org/",
        "https://uk.open-textbook.org/",
        "https://maths.open-textbook.org/",
    ]


def test_a_site_with_books_keeps_its_sitemap_index(tmp_path, monkeypatch):
    target = tmp_path / "site"
    shutil.copytree(FIXTURE_SITE, target)
    collection = target / "collection.yaml"
    collection.write_text(collection.read_text(encoding="utf-8") + SITES, encoding="utf-8")
    monkeypatch.setenv("TEXTBOOK_ROOT", str(target))

    index = portal.sitemap_index()

    assert index.count("<sitemap>") == sum(len(b.profiles) for b in books.discover_books())
    assert "open-textbook.org" not in index
    assert portal.robots_txt().endswith("\nSitemap: https://fixture.example/sitemap.xml\n")
