# Repository shape

The shared engine and design system for the open-textbook.org sites. A site supplies
its books; this repository supplies everything they build with.

## Layout

| Path | Role |
|---|---|
| `src/textbook/` | Pipeline, hooks, scaffold, lint, booklet builder, verifier, portal |
| `assets/` | Core CSS, the figure kit (`assets/figures/src/` → `assets/figures/`), settings/offline/search/booklet runtimes, the docs runtimes (`assets/docs/`: tabs, steps, copy, diagrams) |
| `themes/` | Light/dark theme bundles (`*.yaml` → generated `assets/stylesheets/themes.css`) |
| `assets/stylesheets/layouts/` | Layouts: geometry only, over one DOM |
| `tools/` | TypeScript audit and verification CLI (`tools/src/` → `tools/dist/cli.js`) |
| `tests/` | The engine's pytest suite |
| `scripts/check.sh` | The gate, against a site root |
| `docs/site-contract.md` | What a site supplies, the overlay, root discovery and the action |
| `Dockerfile`, `action.yml` | The build action |

## Build model

- **One process, two roots.** The site root holds `collection.yaml` and `books/`.
  The engine root holds the design system, themes, templates and kit. `textbook.roots`
  resolves both.
- **One build per book × profile.** Tier filtering strips Higher-only pages and
  blocks at build time, so `python -m textbook.pipeline --book <id> --profile <profile>`
  emits each profile under `site/<book>/<profile>/` with its own `site_url`, sitemap
  and 404. One Pagefind index is built over the whole assembled site afterwards
  (`python -m textbook.search`).
- **The root portal** (`python -m textbook.portal`) generates `site/index.html`,
  `404.html`, `_headers`, `robots.txt`, `sitemap.xml` (only with local books),
  `version.json`, `manifest.webmanifest`, `sw.js`, `terms/`, `acknowledgements/`.
- **Assets are an overlay.** `textbook.assets` picks the site's copy over the
  engine's for one path, and combines a directory engine-first. `pipeline.copy_assets`
  copies the result at build time (no symlinks).
- **Hooks** live in `src/textbook/hooks/` and run in the order declared in
  `hooks/__init__.py` / `pipeline.MARKDOWN_HOOKS`.

## Theming

Bundle × subject tint. The model and its rules are in `assets/AGENTS.md`.

- **Cascade:** `assets/stylesheets/extra.css` (structure, zero colours) →
  `assets/stylesheets/themes.css` (generated from `themes/`) → `book.css` (generated
  subject tint) → `book-local.css` (authored per-book overrides).
- **Preferences:** origin-wide `localStorage` keys `textbooks:scheme`
  (`default`|`slate`), `textbooks:theme` (bundle id) and `textbooks:style` (layout
  id), applied pre-paint by the script `hooks/prefs.py` generates and written by
  `assets/settings/settings.js`.
- **Contrast:** every bundle × scheme × book tint is checked from the engine's theme
  tests.

## Cross-repository references

A site that does not hold the proof book or the class map declares where they are
in `collection.yaml → external_refs`. `:::prove` reads the proof manifest; `:::class`
links to the class base URL. A local book always wins. Detail:
`docs/site-contract.md`.

## Hosting

The action builds a site to `site/`. Hosting, caching and redirects belong to the
site repository.
