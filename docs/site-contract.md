# The site contract

The engine is a Python package and a Docker action. A site is a directory tree it
builds. This document is the interface between them: what the engine supplies, what
a site supplies, and how the two are combined.

## Site layout

```
collection.yaml          # title, base_url, themes, layouts, qualifications, books (linked sites, below);
                         # optional keys under "A reference work"
books/<id>/              # one directory per book
  book.yaml, curriculum.yaml, sources.yaml, docs/, problems/, booklet/
assets/figures/*.js      # the site's own figures, by slug
assets/figures/src/*.ts  # their TypeScript sources
assets/data/             # data files the site's figures read
external_refs:           # optional, in collection.yaml (see below)
```

`collection.yaml` is the marker that identifies a site root.

## Root discovery

Every module CLI accepts `--root <path>`. Without it the engine uses
`TEXTBOOK_ROOT`, then walks up from the current directory to the nearest
`collection.yaml`. There is no fallback to the engine's own location: a build with
no site root fails.

```bash
python -m textbook.plan --root /srv/site
python -m textbook.pipeline --root /srv/site --book a-level-maths --profile a-level
```

## Assets are an overlay

The engine ships the design system and the figure kit:

```
assets/stylesheets/  assets/settings/  assets/icons/  assets/offline/
assets/search/       assets/booklet/   assets/sw.js
assets/figures/kit.js, assets/figures/kit/, assets/figures/src/kit/
themes/
```

A site may place a file at any of those relative paths. The build resolves each
asset from the site first and the engine second, so a site file wins. For a whole
directory, the engine's tree is copied first and the site's tree on top. Nothing
about this is hard-coded per book.

The figure loader (`assets/figures/figures.js`), the kernel runtimes and the
`assets/figures/src/` tree are engine-owned; a site's `assets/figures/*.js` are its
own shared figures, by filename slug.

## Themes and layouts

A site may add its own theme bundles in `themes/<id>.yaml`, in the same format as
the engine's, and its own layouts as `assets/stylesheets/layouts/<id>.css` with a
`<id>.svg` thumbnail. A site bundle with an engine bundle's id replaces it. Site
bundles must pass the same contrast rules, so a palette that fails them fails the
build.

| Key in `collection.yaml` | Meaning |
| --- | --- |
| `themes` | Order of the theme menu; bundles not listed follow, by id |
| `themes_exclusive` | `true` offers only the bundles in `themes`; an unknown id fails the build |
| `default_theme` | Bundle a new reader starts on; must be on offer. Defaults to the first listed bundle when `themes_exclusive` is set |
| `layouts`, `default_layout` | Layouts the Settings dialog offers (id, title, description), and the starting one |

## Cross-repository references

A site that does not hold the proof book or the class map declares where they are:

```yaml
external_refs:
  proofs:
    base_url: https://maths.open-textbook.org/proofs/
    manifest: https://maths.open-textbook.org/proofs.yaml
  classes:
    base_url: https://maths.open-textbook.org/numerical-methods/
```

`:::prove <id>` reads the manifest when the local proof book is absent, so it still
knows each proof's title and which qualifications it belongs to. The manifest may
be an HTTP(S) URL, a `file:` URL, or a path relative to the site root (useful for
an offline or pre-deploy build). `:::class <slug>` links to
`<classes.base_url>/<slug>/`; because that declaration carries no manifest, the
link takes the slug as its title and has no signature note. A local proof book or
class map always wins over `external_refs`.

A site without `external_refs` keeps the engine's default behaviour: local books
only, with `/proofs` and `/numerical-methods` as the fallback URLs.

## Linked sites

A site whose books are built and served elsewhere, such as an umbrella portal,
lists them under `books:` in `collection.yaml`:

```yaml
books:
  - id: ie
    title: Irish curriculum
    base_url: https://ie.open-textbook.org/
    description: Junior Cycle and Leaving Certificate maths, applied maths and physics.
```

| Key | Required | Meaning |
| --- | --- | --- |
| `id` | yes | lowercase-hyphenated, unique among the entries |
| `title` | yes | the card's title |
| `base_url` | yes | an absolute `https://` URL with a host, no credentials and no whitespace |
| `description` | no | one line of text under the title |

The landing page renders one card per entry, in the order listed, in a `Sites`
band after the local bands; its kicker is the URL's host, its title links to
`base_url`, and its description, if any, sits under the title as the card body.
Local books and linked sites both render when a site has both. The build never
fetches a `base_url`, and the root sitemap lists only local books.

Any other key, a missing or empty required field, an empty or multi-line
`description`, a duplicate `id` or a `base_url` that is not `https://` fails every
command that reads `collection.yaml`, naming the entry.
With entries present, no qualification may take the band slug `sites`.

## A reference work

A book needs no qualification, curriculum, problem bank or tiers. A book whose
`map.yaml` (its `curriculum:` file) declares `chapters: []` lists its pages under
`pages:`, in reading order. An entry is a page or a part:

```yaml
pages:
  - title: Start here
    path: index.md
  - part: The cluster
    pages:
      - title: Sites and environments
        path: cluster/sites.md
```

The sidebar shows each part as a group; previous and next follow the flattened
order. Listing `index.md` replaces the automatic Home entry. `meta.what_it_is` is
the About page's first section. `oracles: []` with no `problems/` directory skips
verification, and `book.yaml → lint_allow` lists lint categories the book's own
voice permits (for example `voice:contraction`).

These `collection.yaml` keys are optional:

| Key | Meaning |
| --- | --- |
| `imprint: false` | not an Open.Textbook site: no terms or acknowledgements pages, no "who made it", no disclaimer, no project tracker |
| `contact_url` | where "Report a mistake" points; without the imprint there is no default |
| `licence` | absent means the About page states none |
| `sources_root` | directory `:::source` reads from, relative to the site root; `TEXTBOOK_SOURCES_ROOT` overrides it |
| `adr_dir` | directory of `NNNN-*.md` decision records, relative to the site root, else to the sources root |
| `adr_base_url` | where a cited record links: base plus the file stem and `/`, or a template with `{number}`, `{stem}`, `{file}`; unset means a plain citation |
| `search_placeholder`, `short_name` | the landing search's example queries and the web manifest's short name |

## Documentation directives

Containers open with `:::name` at the start of a line and close at a line that is
exactly `:::`. They do not nest; fenced code, `:::source`, `:::adr`, lists and
tables may sit inside any of them.

| Directive | Renders |
| --- | --- |
| `:::tabs Title` / `::tab Label` / `:::` | tabs; without script, stacked labelled sections |
| `:::steps Title` / `::step Label` / `:::` | a numbered overview of every stage, one stage shown, previous and next |
| `:::why Title` … `:::` | a justification behind a disclosure |
| `:::check Question` … `:::` | the question, and the answer behind "Show answer" |
| `:::faq` with `?? Question` entries … `:::` | one disclosure per question |
| `:::source <repo>/<path> [from="…" to="…"] [lines=a-b] [lang=…] [title="…"]` | a highlighted listing captioned `repo · path · La-Lb`, with a copy control |
| `:::adr NNNN` | `ADR-NNNN: <the record's H1>`, linked when `adr_base_url` is set |

A fenced block with a language is highlighted at build time; a ```` ```mermaid ````
block is a diagram drawn in the browser by the pinned Mermaid build
(`@mermaid-js/tiny`, installed with `npm install` or present in the image), its
source text being the content without script. A missing file or marker, a bad
range, an unknown record, malformed container structure or a diagram without the
Mermaid build fails the build.

## Booklet data

`booklet/<book>.yaml` holds `meta`, `sections` and optional `tables`. The widget adapts to
what the data says:

- `meta.strands` (`[{id, title}]`) with a `strand:` on every section groups sections under
  headings and adds a jump bar. Unused, unknown or duplicate strands fail the build. Leave
  it out and the widget shows plain sections.
- `meta.tiered: false` hides the tier selector.
- The board selector and the group filters and badges appear only when there is more than
  one board or more than one group in use.
- A note may contain inline maths as `$...$`; it is rendered to MathML at build time.
- Every booklet offers **By topic** (the order in the YAML) and **A–Z** (one list by item
  name, with the topic shown beside each name). The reader's choice is saved; no data is needed.

## Commands

The module CLIs are unchanged:

| Command | What it does |
| --- | --- |
| `python -m textbook.plan` | lists books and profiles; `--configs` or `--generated` |
| `python -m textbook.scaffold` | writes missing docs stubs and generated CSS |
| `python -m textbook.booklet` | renders booklet data to MathML |
| `python -m textbook.pipeline` | renders one book profile to `site/<book>/` |
| `python -m textbook.portal` | writes the deployment root |
| `python -m textbook.search` | builds the one Pagefind index over `site/` |
| `python -m textbook.verify` | checks the problem banks |
| `python -m textbook.lint` | checks voice and structure |

`scripts/check.sh [site-root]` runs the whole chain against that site.

## The action

`action.yml` is a Docker action with two inputs:

| Input | Default | Meaning |
| --- | --- | --- |
| `root` | `.` | site root, relative to the workspace |
| `command` | `all` | a named command, below |

`command` is one name from a fixed set (`textbook.action.COMMANDS`). Each runs its
steps in order and stops at the first failure with a non-zero exit. An unknown name
fails before any step runs.

| Command | Steps |
| --- | --- |
| `all` | `plan`, `scaffold`, `booklet`, one `pipeline` build per book and profile in `collection.yaml`, `portal`, `search`, `verify`, `lint` |
| `build` | `all` without `verify` and `lint`: the deployable `site/` and its search index |
| `check` | `verify`, `lint`: the content gates only; writes nothing to `site/` |
| `plan` | `plan` |
| `scaffold` | `scaffold` |
| `booklet` | `booklet` |
| `pipeline` | one `pipeline` build per book and profile |
| `portal` | `portal` |
| `search` | `search` |
| `verify` | `verify` |
| `lint` | `lint` |

A single step assumes the steps before it have run: `pipeline` on a checkout that
has not been scaffolded reports the missing stub pages as broken links.

```yaml
- uses: open-textbook/engine@v1
  with:
    root: .
```

The image carries Python 3.12, Node 22, KaTeX, Pagefind and the engine. It has no
Rust, Playwright or solver toolchain.

## Installing the engine

A site pins a tag:

```toml
dependencies = [
  "textbook @ git+https://github.com/open-textbook/engine@v1.0.0",
]
```

The wheel includes the Python package, the core assets, themes and tools. The
version is the engine repository's own git tag.

## What the engine does not own

A site owns `collection.yaml`, `books/`, its own figures and data, and any asset
override. The engine never writes a book's authored pages; the scaffold only fills
a stub that carries its own marker.
