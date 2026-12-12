"""The documentation directives: code, ``:::source``, ``:::adr`` and the containers.

Each case drives the hooks with a hand-written config and a temporary sources tree,
so nothing here depends on the site the suite runs against.
"""

from __future__ import annotations

import textwrap
from pathlib import Path
from types import SimpleNamespace

import markdown as markdown_lib
import pytest

from textbook import config as cfg
from textbook import hooks, pipeline
from textbook.hooks import _stash, adr, callouts, code, containers, maths, mathlt, runtime, sources

CHAIN = (code, sources, adr, containers, callouts, mathlt)


def page(path: str = "part/page.md", url: str = "part/page/") -> SimpleNamespace:
    return SimpleNamespace(url=url, file=SimpleNamespace(src_path=path))


def config(tmp_path: Path, **extra) -> dict:
    values = {"sources_root": str(tmp_path / "src"), "adr_dir": str(tmp_path / "adr"), "adr_base_url": ""}
    values.update(extra)
    return {"extra": values, "docs_dir": str(tmp_path / "docs")}


def render(text: str, tmp_path: Path, **extra) -> str:
    """The page body as the pipeline renders it, through the hooks that concern it,
    in the registry's order (the book-bound hooks before them need a real book).
    """
    target, settings = page(), config(tmp_path, **extra)
    body = textwrap.dedent(text)
    for hook in hooks.MARKDOWN_HOOKS:
        if hook in CHAIN:
            body = hook.on_page_markdown(body, target, settings)
    content = markdown_lib.markdown(body, extensions=pipeline.EXTENSIONS, output_format="html5")
    for step in (maths, _stash, runtime):
        content = step.on_page_content(content, target, settings)
    return content


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    values = tmp_path / "src" / "repo" / "chart" / "values.yaml"
    values.parent.mkdir(parents=True)
    values.write_text(
        "# values\nreplicas: 2\nimage:\n  repository: example/app\n  tag: \"1.0\"\nend: true\n",
        encoding="utf-8",
    )
    records = tmp_path / "adr"
    records.mkdir()
    (records / "0085-a-tenant-is-a-team.md").write_text(
        "---\nstatus: accepted\n---\n\n# A tenant is a team, not a `namespace`\n\nBody.\n",
        encoding="utf-8",
    )
    (records / "0007-old.md").write_text("# Seven\n", encoding="utf-8")
    return tmp_path


def test_the_new_hooks_run_in_their_declared_order():
    order = [hook.__name__.rsplit(".", 1)[-1] for hook in hooks.MARKDOWN_HOOKS]
    assert pipeline.MARKDOWN_HOOKS is hooks.MARKDOWN_HOOKS
    assert order.index("systems") < order.index("code") < order.index("sources")
    assert order.index("sources") < order.index("adr") < order.index("containers")
    assert order.index("containers") < order.index("callouts") < order.index("mathlt")


def test_a_fence_with_a_language_is_highlighted_with_a_copy_control(tmp_path):
    html = render("```yaml\nkind: Team  # $HOME\n```\n", tmp_path)
    assert '<span class="nt">kind</span>' in html
    assert "$HOME" in html and "arithmatex" not in html
    assert 'command="--copy" commandfor="code-1"' in html
    assert 'data-tb-copy hidden' in html
    assert 'src="../../assets/docs/docs.js"' in html


def test_a_fence_without_a_language_stays_plain(tmp_path):
    html = render("```\na < b\n```\n", tmp_path)
    assert "<pre><code>a &lt; b\n</code></pre>" in html
    assert "data-tb-copy" not in html


def test_directives_inside_a_fence_are_shown_not_expanded(tmp_path):
    html = render("````markdown\n:::tabs Title\n::tab One\n:::\n:::source nowhere/x\n````\n", tmp_path)
    assert "tb-tabs" not in html
    assert ":::source nowhere/x" in html


def test_a_mermaid_fence_keeps_its_source_and_loads_the_diagram_runtime(tmp_path):
    html = render("```mermaid\nflowchart LR\n  A --> B\n```\n", tmp_path)
    assert '<figure class="tb-diagram" id="diagram-1" data-tb-diagram>' in html
    assert "A --&gt; B" in html
    assert 'src="../../assets/docs/diagrams.js"' in html


def test_a_page_without_components_gets_no_runtime(tmp_path):
    assert "<script" not in render("Plain prose.\n", tmp_path)


def test_source_includes_the_whole_file_with_a_caption(tree):
    html = render(":::source repo/chart/values.yaml\n", tree)
    assert '<span class="tb-code__repo">repo</span> · <span class="tb-code__path">chart/values.yaml</span>' in html
    assert "tb-code__lines" not in html
    assert "example/app" in html and "end" in html


def test_source_from_to_takes_the_marked_lines_inclusive(tree):
    html = render(':::source repo/chart/values.yaml from="image:" to="tag:" title="The image"\n', tree)
    assert "L3-L5" in html
    assert '<span class="tb-code__title">The image</span>' in html
    assert "replicas" not in html and "end" not in html.split("tb-code__pre")[1]


def test_source_lines_takes_a_range(tree):
    html = render(":::source repo/chart/values.yaml lines=2-2 lang=yaml\n", tree)
    assert "L2-L2" in html and "replicas" in html and "repository" not in html


@pytest.mark.parametrize(
    "line, message",
    [
        (":::source repo/chart/missing.yaml", "no such file"),
        (':::source repo/chart/values.yaml from="nowhere"', "from='nowhere' is not in the file"),
        (':::source repo/chart/values.yaml from="image:" to="replicas"', "to='replicas'"),
        (":::source repo/chart/values.yaml lines=4-99", "outside 1-6"),
        (":::source repo/chart/values.yaml lines=5-3", "outside 1-6 or reversed"),
        (":::source repo/../../etc/passwd", "leaves the sources root"),
        (":::source repo/chart/values.yaml colour=red", "unknown option"),
        (':::source repo/chart/values.yaml lines=1-2 from="x"', "not both"),
        (":::source values.yaml", "expected <repo>/<path>"),
    ],
)
def test_a_source_that_cannot_be_found_fails_the_build(tree, line, message):
    with pytest.raises(sources.SourceError, match=message):
        render(line + "\n", tree)


def test_source_without_a_sources_root_fails(tree):
    with pytest.raises(sources.SourceError, match="no sources root"):
        render(":::source repo/chart/values.yaml\n", tree, sources_root="")


def test_the_environment_overrides_the_declared_sources_root(tmp_path, monkeypatch):
    site = tmp_path / "site"
    site.mkdir()
    (site / "collection.yaml").write_text("title: T\nsources_root: ../declared\n", encoding="utf-8")
    from textbook import book as books, roots

    roots.set_root(site)
    books._collection_at.cache_clear()
    try:
        assert cfg.reference_paths()["sources_root"] == str((tmp_path / "declared").resolve())
        monkeypatch.setenv(cfg.SOURCES_ROOT_ENV, str(tmp_path / "mounted"))
        assert cfg.reference_paths()["sources_root"] == str((tmp_path / "mounted").resolve())
    finally:
        roots.reset_root()
        books._collection_at.cache_clear()


def test_adr_cites_the_record_title_from_its_heading(tree):
    html = render(":::adr 0085\n", tree)
    assert '<cite><span class="tb-adr__id">ADR-0085</span>: ' in html
    assert "A tenant is a team, not a <code>namespace</code>" in html
    assert "<a " not in html


def test_adr_links_when_a_base_url_is_set(tree):
    html = render(":::adr 85\n", tree, adr_base_url="https://docs.example/decisions/")
    assert 'href="https://docs.example/decisions/0085-a-tenant-is-a-team/"' in html
    templated = render(":::adr 7\n", tree, adr_base_url="https://x.example/adr/{number}.html")
    assert 'href="https://x.example/adr/0007.html"' in templated


def test_an_unknown_adr_fails_the_build(tree):
    with pytest.raises(adr.RecordError, match="no record 0099"):
        render(":::adr 0099\n", tree)


TABS = """\
:::tabs A tenant, from intent to live
::tab Intent · `k8.tenancy`
What the team writes.
```yaml
kind: Team
```
::tab Compiled
:::source repo/chart/values.yaml from="image:" to="tag:"
:::
"""


def test_tabs_are_stacked_labelled_sections_in_the_markup(tree):
    html = render(TABS, tree)
    assert '<div class="tb-tabs" data-tb-tabs="data-tb-tabs" id="tabs-1">' in html
    assert '<p class="tb-tabs__title" id="tabs-1-title">A tenant, from intent to live</p>' in html
    assert 'id="tabs-1-1-label">Intent · <code>k8.tenancy</code></p>' in html
    assert html.count('class="tb-tabs__panel"') == 2
    assert "hidden" not in html.split("tb-tabs__panel")[1].split(">")[0]
    assert "example/app" in html


STEPS = """\
:::steps A change, source to cluster
::step Merge
Merge it.
::step Render
- a list
- right after the label
:::
"""


def test_steps_carry_a_numbered_overview_of_every_stage(tree):
    html = render(STEPS, tree)
    assert '<ol aria-labelledby="steps-1-title" class="tb-steps__overview">' in html
    assert '<a class="tb-steps__link" href="#steps-1-2">' in html
    assert "Step 2 of 2" in html
    assert "<li>a list</li>" in html


def test_why_check_and_faq_are_native_disclosures(tree):
    html = render(
        """\
        :::why Why a team?
        Because.
        :::adr 0085
        :::

        :::check What file?
        `team.yaml`.
        :::

        :::faq
        ?? Can a team create a namespace?
        No.
        ?? Who removes a team?
        The owners.
        :::
        """,
        tree,
    )
    assert '<details class="tb-why">\n<summary>Why a team?</summary>' in html
    assert "ADR-0085" in html.split("tb-why")[1].split("</details>")[0]
    assert '<p class="tb-check__question"><span class="tb-check__kind">Check</span> What file?</p>' in html
    assert "<summary>Show answer</summary>" in html
    assert html.count('<details class="tb-faq__item">') == 2


def test_a_callout_may_sit_inside_a_container(tree):
    html = render(":::why Why?\n> **Watch out.** Careful.\n:::\n", tree)
    assert 'class="callout callout--error"' in html.split("tb-why")[1]


@pytest.mark.parametrize(
    "text, message",
    [
        (":::tabs T\n::tab A\nx\n", "never closed"),
        (":::tabs T\n::tab A\n:::why W\nx\n:::\n:::\n", "do not nest"),
        ("Prose.\n:::\n", "closes no open container"),
        ("::tab Loose\n", "outside a :::tabs"),
        (":::tabs T\nIntro.\n::tab A\nx\n:::\n", "content before its first ::tab"),
        (":::steps T\n::tab A\nx\n:::\n", "::tab inside :::steps"),
        (":::why\nx\n:::\n", "needs a title"),
        (":::faq Title\n?? Q\nA\n:::\n", "takes no title"),
        (":::check Q\n\n:::\n", "is empty"),
        (":::tabs T\n::tab\nx\n:::\n", "needs a label"),
    ],
)
def test_malformed_containers_fail_with_the_line(tree, text, message):
    with pytest.raises(containers.ContainerError, match=message):
        render(text, tree)


def test_ids_are_unique_across_a_page(tree):
    html = render(TABS + "\n" + TABS, tree)
    assert 'id="tabs-2"' in html
    assert 'id="code-1"' in html and 'id="code-3"' in html


def test_the_stash_survives_markdown_and_is_restored_once(tmp_path):
    target = page()
    token = _stash.put(target, "<pre>$x$\n\n  y</pre>")
    content = markdown_lib.markdown(f"Before.\n{token}\nAfter.", extensions=pipeline.EXTENSIONS)
    restored = _stash.restore(content, target)
    assert "<pre>$x$\n\n  y</pre>" in restored and _stash.ATTRIBUTE not in restored


def test_runtime_scripts_are_relative_to_the_page():
    content = '<div data-tb-steps></div><figure data-tb-diagram></figure>'
    out = runtime.on_page_content(content, page(url="a/b/c/"), {})
    assert '<script type="module" src="../../../assets/docs/docs.js"></script>' in out
    assert '<script type="module" src="../../../assets/docs/diagrams.js"></script>' in out
    assert code.DIAGRAM == "mermaid"


def test_lint_reads_directive_lines_as_structure_not_prose():
    from textbook import lint

    text = ':::why Why is it so?\nBecause.\n:::\n:::steps S\n::step One\n- a\n- b\n:::\n:::source r/p from="a  b"\n'
    prose = [stripped for _n, _raw, stripped in lint.prose_lines(text)]
    assert not any(lint.DOUBLE_WORD.search(line) for line in prose)
    assert not any(lint.DOUBLE_SPACE.search(line) for line in prose)
    assert lint.lists_without_a_blank_line(text) == []
