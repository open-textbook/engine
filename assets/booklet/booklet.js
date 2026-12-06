(() => {
  "use strict";

  // `currentScript` may be an SVG script, which has no `src`; this one is a `<script>`.
  const script = /** @type {HTMLScriptElement | null} */ (document.currentScript);
  const dataUrl = script
    ? new URL("booklet.json", script.src).toString()
    : "booklet.json";
  const STORE_KEY = "textbook-booklet-v1";
  const GROUP_ORDER = ["given", "question", "know"];

  /**
   * The shapes `booklet.json` supplies: a contract with `textbook.booklet` in Python.
   * An optional field is one a book may omit.
   * @typedef {object} BookletBoard
   * @property {string} name  the board, as the reader knows it
   * @property {string} code  its specification code */

  /** @typedef {object} BookletGroupMeta  @property {string} [label]  the badge's words
   * @property {string} [tone]  a badge tone: `accent`, `muted` or `warn`
   * @property {string} [chip]  the words on the filter chip */

  /** @typedef {object} BookletMeta
   * @property {string} [title]  the panel's accessible name
   * @property {string} [panel_title]  the heading, where it differs from `title`
   * @property {string} [short]  the button's label  @property {string} [tab_label]
   * @property {string} [table_label]  @property {string} [item_label]  `formulae` or `equations`
   * @property {string} [search_placeholder]  @property {string} [series]
   * @property {number} [year]  the exam year, when the booklet has one
   * @property {string} [default_board]  @property {string} [note]
   * @property {string} [basis]  @property {boolean} [tiered]  `false` for an untiered book
   * @property {Record<string, string>} provenance  the source named per board
   * @property {Record<string, BookletBoard>} boards
   * @property {Record<string, BookletGroupMeta>} groups
   * @property {BookletStrand[]} [strands]  the areas sections are grouped under, in order */

  /** @typedef {object} BookletStrand  @property {string} id  @property {string} title */

  /** @typedef {object} BookletItem
   * @property {string} id  @property {string} name  @property {string} [note]
   * @property {string} [note_html]  the note with its inline maths rendered
   * @property {string} [latex]  the source, kept for the search index
   * @property {string[]} [keywords]  @property {string[]} [tier]  absent if untiered
   * @property {Record<string, string>} provision  the group each board puts it in
   * @property {string} mathml  the formula, rendered at build time */

  /** @typedef {object} BookletSection  @property {string} id  @property {string} title
   * @property {string} [strand]  the strand this section sits under
   * @property {BookletItem[]} items */

  /** @typedef {object} BookletTable
   * @property {string} id  @property {string} title  @property {string[]} [tier]
   * @property {string[]} columns  @property {string[][]} rows */

  /** @typedef {object} BookletData  @property {BookletMeta} meta
   * @property {BookletSection[]} sections  @property {BookletTable[]} tables */

  /** @typedef {object} PanelRect  @property {number} left  @property {number} top
   * @property {number} width  @property {number} height */

  /** @typedef {object} BookletState
   * @property {boolean} open  @property {string} board  @property {string} tier
   * @property {string} tab  @property {string} order  @property {string[]} groups  @property {string} query
   * @property {boolean} loaded  @property {BookletData | null} data
   * @property {PanelRect | null} rect  the panel's size and place, once moved */

  /** @type {BookletState} */
  const state = {
    open: false,
    board: "aqa",
    tier: "F",
    tab: "formulae",
    order: "topic",
    groups: [...GROUP_ORDER],
    query: "",
    rect: null,
    loaded: false,
    data: null,
  };

  /** @type {HTMLElement} */
  let panel;
  /** @type {HTMLButtonElement} */
  let fab;
  /** @type {Window | null} */
  let pipWindow = null;

  const ENTITIES = /** @type {Record<string, string>} */ ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
  });

  /** A string safe to interpolate into markup.
   * @param {unknown} value  @returns {string} */
  const esc = (value) => String(value).replace(/[&<>\"]/g, (c) => ENTITIES[c]);

  /** @param {ParentNode} root  @param {string} selector
   * @returns {HTMLElement} */
  function el(root, selector) {
    return /** @type {HTMLElement} */ (root.querySelector(selector));
  }

  /** @param {ParentNode} root  @param {string} selector
   * @returns {HTMLElement[]} */
  function els(root, selector) {
    return /** @type {HTMLElement[]} */ (Array.from(root.querySelectorAll(selector)));
  }

  function loadState() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORE_KEY) || "{}");
      if (saved.board) state.board = saved.board;
      if (saved.tier) state.tier = saved.tier;
      if (saved.tab) state.tab = saved.tab;
      if (saved.order === "az" || saved.order === "topic") state.order = saved.order;
      if (Array.isArray(saved.groups) && saved.groups.length) state.groups = saved.groups;
      if (saved.rect) state.rect = saved.rect;
    } catch {
    }
  }

  function saveState() {
    try {
      localStorage.setItem(
        STORE_KEY,
        JSON.stringify({
          board: state.board,
          tier: state.tier,
          tab: state.tab,
          order: state.order,
          groups: state.groups,
          rect: state.rect,
        }),
      );
    } catch {
    }
  }

  async function ensureData() {
    if (state.loaded) return state.data;
    const res = await fetch(dataUrl, { cache: "force-cache" });
    if (!res.ok) throw new Error(`booklet data: ${res.status}`);
    state.data = await res.json();
    state.loaded = true;
    return state.data;
  }

  /** Whether an item survives the board, tier, group and search filters.
   * @param {BookletItem} item  @param {string} board  @param {string} tier
   * @param {string[]} groups  the groups the reader wants to see
   * @param {string} query  already trimmed and lower-cased
   * @returns {boolean} */
  function itemAllowed(item, board, tier, groups, query, context = "") {
    const group = (item.provision || {})[board];
    if (!group || !groups.includes(group)) return false;
    const tiers = item.tier || [];
    if (tiers.length && !tiers.includes(tier)) return false;
    if (!query) return true;
    const hay = [item.name, item.latex, item.note, context, ...(item.keywords || [])]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return hay.includes(query);
  }

  /** One item, as markup.
   * @param {BookletItem} item  @param {string} group  @param {BookletMeta} meta
   * @param {boolean} showGroup  whether the group badge says anything
   * @returns {string} */
  function itemHtml(item, group, meta, showGroup, where = "") {
    const badge = meta.groups[group] || { label: group, tone: "muted" };
    const note = item.note_html ?? (item.note ? esc(item.note) : "");
    return `<article class="bk-item" data-group="${group}">
      <header class="bk-item__head">
        <span class="bk-item__name">${esc(item.name)}</span>
        ${where ? `<span class="bk-item__where">${esc(where)}</span>` : ""}
        ${showGroup ? `<span class="bk-badge bk-badge--${esc(badge.tone || "muted")}">${esc(badge.label)}</span>` : ""}
      </header>
      <div class="bk-item__formula">${item.mathml}</div>
      ${note ? `<p class="bk-item__note">${note}</p>` : ""}
    </article>`;
  }

  /** The groups the current board's items fall into.
   * @param {BookletData} data  @returns {Set<string>} */
  function groupsInUse(data) {
    const used = new Set();
    for (const section of data.sections) {
      for (const item of section.items) {
        const group = (item.provision || {})[state.board];
        if (group) used.add(group);
      }
    }
    return used;
  }

  /** One table, as markup.
   * @param {BookletTable} table  @returns {string} */
  function tableHtml(table) {
    const head = table.columns.map((c) => `<th scope="col">${esc(c)}</th>`).join("");
    const rows = table.rows
      .map((row) => {
        const cells = row
          .map((cell, i) =>
            i === 0
              ? `<th scope="row">${esc(cell)}</th>`
              : `<td>${esc(cell)}</td>`,
          )
          .join("");
        return `<tr>${cells}</tr>`;
      })
      .join("");
    return `<section class="bk-section" id="bk-table-${esc(table.id)}">
      <h3>${esc(table.title)}</h3>
      <table class="bk-table"><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></section>`;
  }

  /**
   * Show or hide the search box. It filters formulae; tables have no search.
   * @param {boolean} visible */
  function setSearchVisible(visible) {
    const box = /** @type {HTMLInputElement} */ (el(panel, ".bk-search"));
    if (!box) return;
    box.hidden = !visible;
    box.disabled = !visible;
    const order = el(panel, ".bk-order");
    if (order) order.hidden = !visible;
  }

  function renderContent() {
    const data = state.data;
    if (!data) return;
    const content = el(panel, ".bk-content");
    const meta = data.meta;
    const query = state.query.trim().toLowerCase();
    let count = 0;

    if (state.tab === "tables") {
      const tables = data.tables.filter(
        (t) => t.tier === undefined || t.tier.includes(state.tier),
      );
      content.innerHTML = tables.map(tableHtml).join("");
      el(panel, ".bk-count").textContent =
        `${tables.length} ${meta.table_label || "tables"}`;
      setSearchVisible(false);
      return;
    }
    setSearchVisible(true);

    const showGroup = groupsInUse(data).size > 1;
    if (state.order === "az") {
      renderAlphabetical(data, query, showGroup);
      return;
    }
    const strandTitle = Object.fromEntries(
      (meta.strands || []).map((strand) => [strand.id, strand.title]),
    );
    /** @type {{id: string, label: string}[]} */
    const jumps = [];
    let currentStrand = "";
    const html = data.sections
      .map((section) => {
        const context = `${section.title} ${strandTitle[section.strand || ""] || ""}`;
        const items = section.items.filter((item) =>
          itemAllowed(item, state.board, state.tier, state.groups, query, context),
        );
        if (!items.length) return "";
        count += items.length;
        const body = items
          .map((item) => itemHtml(item, item.provision[state.board], meta, showGroup))
          .join("");
        let heading = "";
        if (section.strand && section.strand !== currentStrand) {
          currentStrand = section.strand;
          const id = `bk-strand-${section.strand}`;
          jumps.push({ id, label: strandTitle[section.strand] || section.strand });
          heading = `<h2 class="bk-strand" id="${esc(id)}">${esc(strandTitle[section.strand] || section.strand)}</h2>`;
        } else if (!meta.strands) {
          jumps.push({ id: `bk-sec-${section.id}`, label: section.title });
        }
        const repeats =
          strandTitle[section.strand || ""]?.toLowerCase() === section.title.toLowerCase();
        const title = repeats ? "" : `<h3>${esc(section.title)}</h3>`;
        return `${heading}<section class="bk-section" id="bk-sec-${esc(section.id)}">${title}${body}</section>`;
      })
      .join("");

    const jumpBar =
      jumps.length > 2
        ? `<nav class="bk-jump" aria-label="Jump to">${jumps
            .map(
              (j) =>
                `<button class="bk-jump__btn" type="button" data-target="${esc(j.id)}">${esc(j.label)}</button>`,
            )
            .join("")}</nav>`
        : "";

    content.innerHTML =
      html
        ? jumpBar + html
        : `<p class="bk-empty">Nothing matches that search.</p>`;
    content.scrollTop = 0;
    el(panel, ".bk-count").textContent =
      `${count} ${meta.item_label || "formulae"}`;
  }

  /** The same items, from every section, in one A to Z list under letter headings.
   * @param {BookletData} data  @param {string} query  @param {boolean} showGroup */
  function renderAlphabetical(data, query, showGroup) {
    const content = el(panel, ".bk-content");
    const meta = data.meta;
    const collator = new Intl.Collator(undefined, { sensitivity: "base", numeric: true });
    const rows = data.sections
      .flatMap((section) =>
        section.items
          .filter((item) =>
            itemAllowed(item, state.board, state.tier, state.groups, query, section.title),
          )
          .map((item) => ({ item, letter: letterOf(item.name), where: section.title })),
      )
      .sort((a, b) => collator.compare(a.item.name, b.item.name));
    /** @type {{id: string, label: string}[]} */
    const jumps = [];
    let current = "";
    const html = rows
      .map(({ item, letter, where }) => {
        let heading = "";
        if (letter !== current) {
          current = letter;
          const id = `bk-letter-${letter === "#" ? "other" : letter}`;
          jumps.push({ id, label: letter });
          heading = `<h2 class="bk-strand" id="${id}">${esc(letter)}</h2>`;
        }
        return `${heading}${itemHtml(item, item.provision[state.board], meta, showGroup, where)}`;
      })
      .join("");
    const jumpBar =
      jumps.length > 2
        ? `<nav class="bk-jump" aria-label="Jump to">${jumps
            .map(
              (j) =>
                `<button class="bk-jump__btn" type="button" data-target="${esc(j.id)}">${esc(j.label)}</button>`,
            )
            .join("")}</nav>`
        : "";
    content.innerHTML = html
      ? `${jumpBar}<section class="bk-section">${html}</section>`
      : `<p class="bk-empty">Nothing matches that search.</p>`;
    content.scrollTop = 0;
    el(panel, ".bk-count").textContent = `${rows.length} ${meta.item_label || "formulae"}`;
  }

  /** @param {string} name  @returns {string} the letter an item files under, or `#` */
  function letterOf(name) {
    const first = name.trim().charAt(0).toUpperCase();
    return /[A-Z]/.test(first) ? first : "#";
  }

  /** @param {BookletMeta} meta */
  function applyMeta(meta) {
    const title = meta.title || "Formulae and tables";
    panel.setAttribute("aria-label", title);
    if (meta.panel_title) el(panel, ".bk-title").textContent = meta.panel_title;
    if (meta.short) el(fab, ".bk-fab__label").textContent = meta.short;
    const tab = el(panel, '.bk-tab[data-tab="formulae"]');
    if (tab && meta.tab_label) tab.textContent = meta.tab_label;
    const search = /** @type {HTMLInputElement} */ (el(panel, ".bk-search"));
    if (search && meta.search_placeholder) search.placeholder = meta.search_placeholder;

    const boardIds = Object.keys(meta.boards || {});
    if (boardIds.length && !boardIds.includes(state.board)) {
      state.board =
        meta.default_board && boardIds.includes(meta.default_board)
          ? meta.default_board
          : boardIds[0];
    }

    const tierField = el(panel, ".bk-tier-field");
    if (tierField) tierField.hidden = meta.tiered === false;
    const boardField = el(panel, ".bk-board-field");
    if (boardField) boardField.hidden = boardIds.length < 2;
    const chips = el(panel, ".bk-chips");
    if (chips && state.data) chips.hidden = groupsInUse(state.data).size < 2;

    els(panel, ".bk-chip").forEach((chip) => {
      const name = chip.dataset.group;
      const group = name === undefined ? undefined : meta.groups[name];
      if (group && group.chip) chip.textContent = group.chip;
    });

    const series = el(panel, ".bk-series");
    if (series) {
      series.textContent = meta.series
        ? ` · ${meta.series}`
        : meta.year
          ? ` · exams in ${meta.year}`
          : "";
    }
  }

  function renderControls() {
    const data = state.data;
    if (!data) return;
    const meta = data.meta;
    applyMeta(meta);
    const boardSelect = /** @type {HTMLSelectElement} */ (el(panel, ".bk-board"));
    boardSelect.innerHTML = Object.entries(meta.boards)
      .map(
        ([id, board]) =>
          `<option value="${id}"${id === state.board ? " selected" : ""}>${esc(board.name)} (${esc(board.code)})</option>`,
      )
      .join("");

    const tierSelect = /** @type {HTMLSelectElement} */ (el(panel, ".bk-tier"));
    tierSelect.value = state.tier;

    els(panel, ".bk-chip").forEach((chip) => {
      chip.setAttribute(
        "aria-pressed",
        String(state.groups.includes(chip.dataset.group || "")),
      );
    });
    els(panel, ".bk-order__btn").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.order === state.order));
    });
    els(panel, ".bk-tab").forEach((tab) => {
      tab.setAttribute("aria-selected", String(tab.dataset.tab === state.tab));
    });
    el(panel, ".bk-provenance").textContent =
      meta.provenance[state.board] || meta.note || "";
  }

  function render() {
    renderControls();
    renderContent();
  }

  /** The table a `#booklet=<id>` fragment asked for: the panel opens on the tables
   * tab with that table in view.
   * @returns {string|null} the table id, "" for the tables tab, or null for none */
  function tableFromHash() {
    const match = location.hash.match(/^#booklet(?:=(.+))?$/);
    return match ? decodeURIComponent(match[1] || "") : null;
  }

  /** @param {string} [tableId] */
  function open(tableId) {
    if (tableId !== undefined) state.tab = "tables";
    panel.hidden = false;
    state.open = true;
    fab.setAttribute("aria-expanded", "true");
    ensureData()
      .then(() => {
        render();
        if (tableId) {
          const target = document.getElementById(`bk-table-${tableId}`);
          if (target) target.scrollIntoView({ block: "start" });
        }
      })
      .catch((err) => {
        el(panel, ".bk-content").innerHTML =
          `<p class="bk-empty">Could not load the booklet. ${esc(err.message)}</p>`;
      });
  }

  function close() {
    panel.hidden = true;
    state.open = false;
    fab.setAttribute("aria-expanded", "false");
    if (pipWindow) pipWindow.close();
  }

  /** @param {Element} from  @param {Element} to */
  function copyThemeAttributes(from, to) {
    for (const attr of from.attributes) {
      if (attr.name.startsWith("data-md-") || attr.name === "data-style" || attr.name === "data-theme") {
        to.setAttribute(attr.name, attr.value);
      }
    }
  }

  async function togglePopout() {
    const api = window.documentPictureInPicture;
    if (!api) return;
    if (pipWindow) {
      pipWindow.close();
      return;
    }
    const rect = panel.getBoundingClientRect();
    const pip = await api.requestWindow({
      width: Math.round(rect.width),
      height: Math.round(rect.height),
    });
    for (const sheet of Array.from(document.styleSheets)) {
      try {
        const style = pip.document.createElement("style");
        style.textContent = Array.from(sheet.cssRules)
          .map((rule) => rule.cssText)
          .join("");
        pip.document.head.append(style);
      } catch {
      }
    }
    pip.document.documentElement.style.colorScheme = document.documentElement.style.colorScheme;
    copyThemeAttributes(document.documentElement, pip.document.documentElement);
    copyThemeAttributes(document.body, pip.document.body);
    pip.document.body.classList.add("bk-popout-body");
    pip.document.body.append(panel);
    panel.classList.add("bk--popped");
    pipWindow = pip;
    pip.addEventListener("pagehide", () => {
      pipWindow = null;
      panel.classList.remove("bk--popped");
      document.body.append(panel);
    });
  }

  function bigScreen() {
    return window.matchMedia("(min-width: 720px)").matches;
  }

  function applyRect() {
    if (!state.rect || !bigScreen()) return;
    const width = Math.min(state.rect.width, window.innerWidth);
    const height = Math.min(state.rect.height, window.innerHeight);
    const left = Math.max(0, Math.min(state.rect.left, window.innerWidth - width));
    const top = Math.max(0, Math.min(state.rect.top, window.innerHeight - height));
    panel.style.left = `${left}px`;
    panel.style.top = `${top}px`;
    panel.style.width = `${width}px`;
    panel.style.height = `${height}px`;
  }

  function rememberRect() {
    if (!bigScreen() || panel.classList.contains("bk--popped")) return;
    const r = panel.getBoundingClientRect();
    state.rect = { left: r.left, top: r.top, width: r.width, height: r.height };
    saveState();
  }

  /** @param {HTMLElement} handle */
  function makeDraggable(handle) {
    handle.addEventListener("pointerdown", (event) => {
      const target = /** @type {Element | null} */ (event.target);
      if (!bigScreen() || target?.closest("button, input, select, a")) return;
      const r = panel.getBoundingClientRect();
      const start = { x: event.clientX, y: event.clientY, left: r.left, top: r.top };
      handle.setPointerCapture(event.pointerId);
      /** @param {PointerEvent} e */
      const move = (e) => {
        const left = Math.min(Math.max(0, start.left + e.clientX - start.x), innerWidth - 80);
        const top = Math.min(Math.max(0, start.top + e.clientY - start.y), innerHeight - 60);
        panel.style.left = `${left}px`;
        panel.style.top = `${top}px`;
        panel.style.right = "auto";
        panel.style.bottom = "auto";
      };
      const end = () => {
        handle.removeEventListener("pointermove", move);
        handle.removeEventListener("pointerup", end);
        handle.removeEventListener("pointercancel", end);
        handle.removeEventListener("lostpointercapture", end);
        rememberRect();
      };
      handle.addEventListener("pointermove", move);
      handle.addEventListener("pointerup", end);
      handle.addEventListener("pointercancel", end);
      handle.addEventListener("lostpointercapture", end);
    });
  }

  /** @param {HTMLElement} handle
   * @returns {(width: number, height: number) => void} */
  function makeResizable(handle) {
    const MIN_W = 320;
    const MIN_H = 280;
    /** @param {number} width  @param {number} height */
    const apply = (width, height) => {
      panel.style.width = `${Math.max(MIN_W, Math.min(width, innerWidth - panel.offsetLeft - 8))}px`;
      panel.style.height = `${Math.max(MIN_H, Math.min(height, innerHeight - panel.offsetTop - 8))}px`;
    };
    /** @type {{ x: number, y: number, width: number, height: number } | null} */
    let start = null;
    handle.addEventListener("pointerdown", (event) => {
      if (!bigScreen()) return;
      const rect = panel.getBoundingClientRect();
      start = { x: event.clientX, y: event.clientY, width: rect.width, height: rect.height };
      handle.setPointerCapture(event.pointerId);
      event.preventDefault();
    });
    handle.addEventListener("pointermove", (event) => {
      if (!start || event.buttons !== 1) return;
      apply(start.width + (event.clientX - start.x), start.height + (event.clientY - start.y));
    });
    const stop = () => {
      if (!start) return;
      start = null;
      rememberRect();
    };
    handle.addEventListener("pointerup", stop);
    handle.addEventListener("pointercancel", stop);
    return apply;
  }

  function build() {
    fab = document.createElement("button");
    fab.type = "button";
    fab.className = "bk-fab";
    fab.setAttribute("aria-expanded", "false");
    fab.setAttribute("aria-controls", "formula-booklet");
    fab.innerHTML = `<span aria-hidden="true">Σ</span><span class="bk-fab__label">Formulae</span>`;

    panel = document.createElement("section");
    panel.id = "formula-booklet";
    panel.className = "bk-panel";
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-modal", "false");
    panel.setAttribute("aria-label", "GCSE Mathematics formulae and tables");
    panel.hidden = true;
    panel.innerHTML = `
      <header class="bk-bar">
        <span class="bk-grip" aria-hidden="true"></span>
        <h2 class="bk-title">Formulae &amp; tables</h2>
        <div class="bk-bar__tools">
          <label class="bk-field bk-board-field">Board
            <select class="bk-board"></select>
          </label>
          <label class="bk-field bk-tier-field">Tier
            <select class="bk-tier">
              <option value="F">Foundation</option>
              <option value="H">Higher</option>
            </select>
          </label>
          <button class="bk-icon bk-popout" type="button" title="Pop out (always on top)" aria-label="Pop out">⧉</button>
          <button class="bk-icon bk-close" type="button" title="Close" aria-label="Close">✕</button>
        </div>
      </header>
      <div class="bk-toolbar">
        <input class="bk-search" type="search" placeholder="Search formulae…" aria-label="Search formulae">
        <div class="bk-order" role="group" aria-label="Order">
          <button class="bk-order__btn" type="button" data-order="topic" aria-pressed="true">By topic</button>
          <button class="bk-order__btn" type="button" data-order="az" aria-pressed="false">A–Z</button>
        </div>
        <div class="bk-chips" role="group" aria-label="Show">
          <button class="bk-chip" type="button" data-group="given" aria-pressed="true">Given</button>
          <button class="bk-chip" type="button" data-group="question" aria-pressed="true">In question</button>
          <button class="bk-chip" type="button" data-group="know" aria-pressed="true">Must know</button>
        </div>
      </div>
      <div class="bk-tabs" role="tablist" aria-label="Booklet sections">
        <button class="bk-tab" type="button" role="tab" data-tab="formulae" aria-selected="true">Formulae</button>
        <button class="bk-tab" type="button" role="tab" data-tab="tables" aria-selected="false">Tables</button>
        <span class="bk-count" aria-live="polite"></span>
      </div>
      <div class="bk-content" tabindex="0"></div>
      <footer class="bk-foot"><details class="bk-source"><summary>Source</summary><span class="bk-provenance"></span><span class="bk-series"></span></details></footer>
      <div class="bk-resize" tabindex="0" role="separator" aria-label="Resize booklet"></div>`;

    document.body.append(fab, panel);

    fab.addEventListener("click", () => (state.open ? close() : open()));
    el(panel, ".bk-close").addEventListener("click", close);
    el(panel, ".bk-popout").addEventListener("click", togglePopout);
    el(panel, ".bk-content").addEventListener("click", (event) => {
      const button = /** @type {HTMLElement} */ (event.target).closest(".bk-jump__btn");
      if (!(button instanceof HTMLElement)) return;
      const target = el(panel, `#${CSS.escape(button.dataset.target || "")}`);
      if (target) target.scrollIntoView({ block: "start" });
    });

    const boardSelect = /** @type {HTMLSelectElement} */ (el(panel, ".bk-board"));
    boardSelect.addEventListener("change", () => {
      state.board = boardSelect.value;
      saveState();
      render();
    });
    const tierSelect = /** @type {HTMLSelectElement} */ (el(panel, ".bk-tier"));
    tierSelect.addEventListener("change", () => {
      state.tier = tierSelect.value;
      saveState();
      render();
    });
    const search = /** @type {HTMLInputElement} */ (el(panel, ".bk-search"));
    search.addEventListener("input", () => {
      state.query = search.value;
      renderContent();
    });
    els(panel, ".bk-order__btn").forEach((button) => {
      button.addEventListener("click", () => {
        state.order = button.dataset.order === "az" ? "az" : "topic";
        saveState();
        renderControls();
        renderContent();
      });
    });
    els(panel, ".bk-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const group = chip.dataset.group;
        if (!group) return;
        state.groups = state.groups.includes(group)
          ? state.groups.filter((g) => g !== group)
          : [...state.groups, group];
        saveState();
        renderContent();
        chip.setAttribute("aria-pressed", String(state.groups.includes(group)));
      });
    });
    els(panel, ".bk-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        const name = tab.dataset.tab;
        if (!name) return;
        state.tab = name;
        saveState();
        render();
      });
    });

    panel.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        close();
        fab.focus();
      }
    });

    makeDraggable(el(panel, ".bk-bar"));
    const resizeTo = makeResizable(el(panel, ".bk-resize"));
    el(panel, ".bk-resize").addEventListener("keydown", (event) => {
      const step = event.shiftKey ? 24 : 8;
      const rect = panel.getBoundingClientRect();
      if (event.key === "ArrowRight") resizeTo(rect.width + step, rect.height);
      else if (event.key === "ArrowLeft") resizeTo(rect.width - step, rect.height);
      else if (event.key === "ArrowDown") resizeTo(rect.width, rect.height + step);
      else if (event.key === "ArrowUp") resizeTo(rect.width, rect.height - step);
      else return;
      event.preventDefault();
      rememberRect();
    });

    if (!("documentPictureInPicture" in window)) {
      el(panel, ".bk-popout").hidden = true;
    }

    if (state.open) open();
  }

  function init() {
    loadState();
    build();
    applyRect();
    const table = tableFromHash();
    if (table !== null) open(table);
    window.addEventListener("hashchange", () => {
      const requested = tableFromHash();
      if (requested !== null) open(requested);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();
