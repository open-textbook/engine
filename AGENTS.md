# AGENTS.md — the shared engine

`textbook` is one package in a **src layout** under `src/` (hatchling). It renders a
site's books to static HTML, generates the docs tree and CSS, verifies the banks and
builds the landing page. Nothing here knows a subject. `SHAPE.md` has the module map
and `docs/site-contract.md` is the interface with a site.

**Paths:** `textbook.roots` is the one place that resolves them. The site root comes
from `--root`, then `TEXTBOOK_ROOT`, then the nearest `collection.yaml` above the
working directory. The engine's own assets come from `TEXTBOOK_ENGINE_ROOT`, the
wheel's `_engine` data, or the source checkout. Never derive either from
`__file__` in a hook.

## Rules

- **One renderer.** `pipeline.py` is the site; no MkDocs, no plugin system.
- **No colour in the engine.** Bundles apply it through `themes.css`.
- **Assets are an overlay.** Resolve a path through `textbook.assets`; a site file
  at the same relative path wins over the engine's copy. A directory is copied
  engine first, site second.
- **The engine never owns a book.** A site supplies `collection.yaml`, `books/`,
  its own `assets/figures` and `assets/data`. The scaffold only fills a stub that
  carries its own marker.
- **Cross-repo links resolve through `external_refs`.** A local proof book or class
  map always wins. The manifest may be a URL, a `file:` URL or a site-relative path.
- **The verifier proves algebra, not argument.** A general solution of an ODE or
  recurrence is verified by substitution (`checkodesol`, `rsolve`): the arbitrary
  constant makes its form non-unique. A new oracle: a module under
  `src/textbook/verify/oracles/`, its name in `ORACLE_MODULES`, its kinds in
  `KIND_ORACLE`.

## Maths

- Markdown escapes `<`, `>`, `&` inside `$…$`; `hooks/maths.py` unescapes before
  KaTeX (`src/textbook/js/katex-render.mjs`) — bypass it and maths breaks.
- A bad expression becomes `.math-error` and the build **still exits 0**: grep after
  every build.
- A raw `£` in an equation is a trap: use `\pounds` or keep currency outside maths.
  `aligned` works.

## Hooks

- Order is declared in `hooks/__init__.py` and `pipeline.MARKDOWN_HOOKS`: change both
  and add a case to the hook tests.
- Never name a hook parameter `html` (it shadows the module). Resolve paths from
  `config.extra` through `textbook/config.py`, never `__file__`.
- Figure slugs come from a book's `docs/assets/figures/*.js` and the site's
  `assets/figures/*.js`; filename = slug. An unknown `:::figure` slug fails the
  build, and `hooks/figures.py` raises when a book reuses a site shared name. Only
  `:::figure` injects the loader (not raw `<maths-figure>`); modules export
  `mount(el)`.
- `:::prove` and `:::class` emit plain links. They read the local registry, then
  `collection.yaml → external_refs`.
- `hooks/code.py`, `sources.py` and `adr.py` set finished HTML aside through
  `hooks/_stash.py`; it is restored after `maths`, so no listing is read as maths or
  Markdown. `hooks/containers.py` runs after them, so a listing cannot open or close a
  container. `hooks/runtime.py` adds `assets/docs/*.js` only to pages that need them.
  Source and record paths come from `config.reference_paths()`.
- `hooks/contents.py`: a page with more than five `h2`s gets a contents nav after
  its first paragraph; place it with `:::contents`, opt out with `:::no-contents`.
  `:::method-index` builds a letter-grouped `<details>` index from the page's own
  `h3`s, no script.

## Page shell

`src/textbook/templates/page.html` and `src/textbook/css/`: check both schemes and
the preferences script. Its inline modules (phone drawer, current ToC section) are
enhancements; the page must stay whole with scripting off.

## Tests

`tests/` holds the engine's own suite: config, hooks, verification, lint, plan, the
asset overlay, root discovery and external references. Tests for a particular book's
content live with that book's site, not here. `python -m pytest tests` runs against
`tests/fixtures/site`; `scripts/check.sh <site-root>` runs the whole gate against a
real site.
