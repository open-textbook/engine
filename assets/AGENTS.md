# AGENTS.md — the shared design system

`assets/` reaches every book. This file owns the figure contract, the theme model, layouts
and the booklet widget.

## Figures: draw through the kit, choose no number

`assets/figures/kit.js` is every figure's surface; `assets/figures/` is the shared library.
The kit is TypeScript in `assets/figures/src/`, emitted by `node tools/build.mjs kit` and
**committed** (`scripts/check.sh` fails on drift). Import only the layer you need: `kit/text.js`, `kit/frame.js`,
`kit/draw.js`, `kit/controls.js`, `kit/interact.js`, `kit/drag.js`.

Each rule is checked, not trusted:

- **`SIZE`, never a hand-chosen number.** A 560-unit viewBox at 322.8px scales by 0.576, so
  `16` renders 9.2px and `15` 8.6px, under the **9px floor**.
- **`label()`, never a hand-written `<text>`.** `fig-*` paints shapes (`fill`/`stroke`),
  `text-*` paints words (`color`); a class setting only `color` leaves SVG `<text>` at its
  initial black, invisible on a dark panel. `label()` defaults to `text-ink`.
- **`fig-*` fills.** A class `fill` beats a `fill="none"` attribute, so `class="fig-accent"
  fill="none"` is filled: use `fig-line` (accent stroke), `fig-grid` (grey stroke) or
  `style="fill:none"`; `path()` does it for you. Classes: `fig-accent`, `fig-warn`,
  `fig-good`, `fig-ink`, `fig-grid`, `fig-line`.
- **`scale()`** maps domain → range (`.invert` back) and raises on a zero-width domain.
  **`axes()`** returns the mappers as well as the string; the marks (`line`, `circle`,
  `rect`, `polygon`, `path`, `arrow`, `curve`, `graph`, `area`, `dots`, `bars`) are pure.
- **`sigfig()`** for a rounded answer (`6`, `6.0`, `6.00` are three claims); **`seed()`**,
  never `Math.random`.
- **A draggable handle needs a backing control** (`draggable()` throws): the control holds the
  value and the keyboard path; no `tabindex`, no second focus stop.
- **An animation needs a scrubber and a still**: `animate()` gives both and honours
  `prefers-reduced-motion`.
- **`check()` compares against a value the bank proved**: numeric with tolerance, not algebra.
- **Composite controls carry `.value`** (`segmented`, `stepper`, `table`), so `react(control,
  draw)` binds any; every control is a native element.
- **`camera3d()`** for a solid (vertex order free); **`vectorField()`** turns data units into a
  direction through the mappers, so a flipped axis cannot flip the arrows; **`venn()`** places each label at the point
  furthest inside its region.
- **`practice()` generates questions and never claims they are checked**; never
  write "checked by a computer".
- **A figure that states arithmetic declares it**: call `claim([{ expression, values, answer,
  shown }])` (from `panel()`) once per redraw for **every number printed**, not only totals;
  `python -m textbook.working` proves each exactly and requires `shown` in the readout. Never
  parse the readout back.
- **Never runtime LaTeX**: `$…$` injected at runtime reaches the reader as dollar signs.
- **`diagram()`** when the meaning is its named parts: one button per part, and the buttons
  are the focus stops — never a focusable `<g>` as well.

`node tools/dist/cli.js kit site` checks this on a real page, `kit-pure` under plain `node`,
`audit site --mobile` at 390px.

### Kernels

`assets/data/solvers/` is the committed `ot-solve` bundle. Import `../data/solvers/<id>/kernel.js`; its
top-level `await` makes it a value at import, so `mount` stays synchronous.
`assets/figures/kernel.js` loads it; `assets/figures/kernel-lab.js` is the shared visual
language (`field`, `line`, `plane`, `estimate`, each above a trace).

- **Never `claim()` a simulated number**: the selftest proves it.
- **Controls come from the manifest** (`kernel.spec(name)`); **a status is not a verdict**
  (`Unstable` means only that the numbers stopped being usable).
- **Never edit the bundle**: change `solvers/ot-solve`, run `scripts/build-solvers.sh`, commit
  its output. `solvers/ABI.md` is the contract.

## Before you add a shared thing

- **Two books need it → `assets/`**; a book's `docs/assets/` holds only its own. A book
  figure module goes in `books/<id>/docs/assets/figures/` (skill `build-guided-figure`).
- **Two figures do the same thing → the kit.** `grep -l` the idiom across modules first.
- **Two books want the same figure → `assets/figures/`**, mountable by filename everywhere; a
  book module of the same name fails the build. Generic tools only (a set diagram, a number
  line, a grid), not a topic figure such as `circular-motion`.
- **Check `ideas.md` before a new interaction**; delete the entry once built.

## Files

- `assets/stylesheets/extra.css` is plumbing and **declares no colour token** (it would
  outrank every bundle; `tests/test_themes.py` enforces it).
- `assets/stylesheets/themes.css` is generated from `themes/*.yaml`; a book's
  `docs/assets/stylesheets/book.css` carries only its tint, `book-local.css` its components.
- `assets/docs/docs.js` (tabs, steps, copy) and `assets/docs/diagrams.js` (Mermaid) only
  enhance markup that is whole without them; `diagrams.js` fetches the pinned
  `mermaid.tiny.js` the build copies beside it, never a CDN.
- `assets/figures/figures.js` is the loader, `assets/booklet/booklet.js` the booklet widget,
  `assets/settings/settings.js` the only writer of preference keys. `assets/sw.js` is a
  deliberate exception to the no-JS rule.
- **Icons are the only fixed colour.** `assets/icons/app-icon.svg` keeps the page rules,
  `favicon.svg` drops them (`tests/test_pwa.py` pins both); `apple-touch-icon.png` is the one
  raster (`assets/icons/README.md`).
- Shared files live **once**, listed in `scaffold.SHARED_FILES` (or a directory in
  `SHARED_DIRS`); `assets/figures/*.js` is copied *flat* into each book. **Never a symlink**:
  where `core.symlinks` is false it ships as a file holding its target path.

## The theme model

A book's look is the **bundle** the reader chose × the **subject tint** the book contributes.

- A **bundle** (`themes/<id>.yaml`): complete light and dark palettes plus typography, for
  every book. Never a subject's identity in a bundle.
- A **tint** (`book.yaml → theme`): `--tb-book-*` values each bundle composes
  (`--tb-accent: var(--tb-book-accent, #6ea8d8);`); a bundle may refuse a token under
  `fixed:` (`clean` refuses the accent). Never a surface or a font in a book.

**Contrast** (`tests/test_themes.py`, every bundle × book × scheme): ink 7:1, link 4.5:1,
accent 4.5:1, `accent_ink` 4.5:1 on the accent (text knocked out of the accent uses
`accent_ink`, never the paper). **Fix the palette, not the threshold.**

**Add a bundle:** copy one in `themes/`; both palettes complete (every `SCHEME_TOKENS` entry
in `engine/src/textbook/book.py`); add the id to `collection.yaml → themes` (menu order); run
`python -m textbook.scaffold`, then `pytest tests/test_themes.py`.

**Preferences:** origin-wide keys `textbooks:scheme` (`default`/`slate`), `textbooks:theme`
(bundle id) and `textbooks:style` (layout id). `engine/src/textbook/hooks/prefs.py` generates
the one pre-paint script, placed by `$prefs_script` in each template: **keep it ahead of every
stylesheet**, and never path-scope a key.

**Current-state marks** (the page contents nav, the ToC) use underline, gutter bar and
`aria-current`, never colour alone and never weight (it rewraps the label).

## Layouts

A layout is **pure geometry over one DOM**: `assets/stylesheets/layouts/<id>.css` sets size,
spacing, measure and grid, never colour; no Python or template branches on its id. The bundle
owns font families, the layout font size and measure.

`tests/test_layout_contract.py` enforces with a CSS parser (one bad fixture per rule in
`tests/fixtures/layouts/`):

- One `@layer layout { … }` block; every selector starts `:root[data-style="<id>"]`; no
  nesting, no `!important`.
- Allowlisted properties only (display, grid, flex, box model, type size and shape, lists,
  `color`, borders but not `border-image*`, `break-inside: avoid`). Custom properties are
  `--<id>-*`, declared in the same file.
- No literal colour, `url()`, gradient or image. `color` takes only palette text tokens;
  `background` is `transparent`; borders and `column-rule` use `--tb-rule`, `--tb-accent` or
  `--card-accent-active`; `font-family` is `--tb-font-*`; every `var()` is a known token.
- `display: none` only where every subject compound has `[data-optional]` and no `:has()`,
  `:is()`, `:where()`, `:not()`. Never hide by size (`width`, `max-width`, `height`,
  `max-height`, `font-size` never zero; negative margin ≤ 2px literal); no px in widths or
  queries.
- No `@import`, `@font-face`, `@keyframes`, `@property`, `@page`, `prefers-color-scheme`,
  `tb-settings`/`tb-search`/colour-scheme selectors, class or id matched by attribute, or
  partial attribute match.

`tests/test_layouts_browser.py` measures body ≥ 17px, line height ≥ 1.5, a 45–78 character
measure, overflow, 24px targets, phone labels and print.
`tests/test_cascade_layers.py` pins `@layer palette, base, shell, layout, book, chrome;`.

**Add a layout:** `assets/stylesheets/layouts/<id>.css` plus a wireframe `<id>.svg` (viewBox
`0 0 120 80`, `currentColor` only, accents classed `tb-thumb__accent`; `validate_collection`
refuses a layout without one), add `{id, title, description}` to `layouts` in
`collection.yaml`, run the tests. The Layout choice appears once two are listed. New hooks paint in base CSS, never in a layout.

## The booklet widget

Booklet data is per book (`BOOKLETS.md`); the widget is shared. It renders build-time MathML,
never runtime `$…$`. Pop-out uses Document Picture-in-Picture (Chromium only; hidden
elsewhere, the in-page panel is the baseline). It is a deliberate exception to the no-JS rule:
keep it deferred and lazy — nothing beyond the button loads until opened.
