# The site contract

The engine is a Python package and a Docker action. A site is a directory tree it
builds. This document is the interface between them: what the engine supplies, what
a site supplies, and how the two are combined.

## Site layout

```
collection.yaml          # title, base_url, themes, layouts, qualifications, books (linked sites, below)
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
