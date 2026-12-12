// Enhances the documentation components the build writes: tabs, steps and copy
// controls. Every one is whole without this script. Tabs and steps are stacked,
// labelled sections; the copy control is `hidden` in the markup. This module only
// adds behaviour, so a page that fails to load it loses nothing but convenience.
//
// Tabs and steps follow the WAI-ARIA tabs pattern with selection following focus
// (Left/Right, Home/End), and hide unselected panels with `hidden="until-found"`, so
// Find in page still reaches them and `beforematch` selects the panel it found.
// Where `until-found` is unsupported the panel is plainly `hidden`; print shows every
// panel either way.

/**
 * @typedef {object} Group
 * @property {HTMLElement} root
 * @property {HTMLElement[]} tabs
 * @property {HTMLElement[]} panels
 * @property {(index: number) => void} [onSelect]
 */

const UNTIL_FOUND = "onbeforematch" in HTMLElement.prototype;

/** @param {HTMLElement} panel */
function hide(panel) {
  if (UNTIL_FOUND) panel.setAttribute("hidden", "until-found");
  else panel.hidden = true;
}

/**
 * @param {Group} group
 * @param {number} index
 * @param {boolean} focus
 * @param {boolean} [reveal] scroll the tab into view within its own list
 */
function select(group, index, focus, reveal = true) {
  group.tabs.forEach((tab, i) => {
    const on = i === index;
    tab.setAttribute("aria-selected", String(on));
    tab.tabIndex = on ? 0 : -1;
  });
  group.panels.forEach((panel, i) => {
    if (i === index) {
      panel.removeAttribute("hidden");
      panel.tabIndex = 0;
    } else {
      hide(panel);
      panel.removeAttribute("tabindex");
    }
  });
  const tab = group.tabs[index];
  if (reveal) {
    tab.scrollIntoView(
      /** @type {ScrollIntoViewOptions} */ ({ block: "nearest", inline: "nearest", container: "nearest" }),
    );
  }
  if (focus) tab.focus();
  if (group.onSelect) group.onSelect(index);
}

/** @param {Group} group */
function selected(group) {
  return Math.max(0, group.tabs.findIndex((tab) => tab.getAttribute("aria-selected") === "true"));
}

/**
 * @param {Group} group
 * @param {KeyboardEvent} event
 */
function onKey(group, event) {
  const last = group.tabs.length - 1;
  const current = group.tabs.indexOf(/** @type {HTMLElement} */ (event.currentTarget));
  const moves = {
    ArrowRight: current === last ? 0 : current + 1,
    ArrowLeft: current === 0 ? last : current - 1,
    Home: 0,
    End: last,
  };
  const target = moves[/** @type {keyof typeof moves} */ (event.key)];
  if (target === undefined) return;
  event.preventDefault();
  select(group, target, true);
}

/** @param {Group} group */
function wire(group) {
  group.tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => select(group, index, false));
    tab.addEventListener("keydown", (event) => onKey(group, event));
  });
  group.root.addEventListener("beforematch", (event) => {
    const index = group.panels.indexOf(/** @type {HTMLElement} */ (event.target));
    if (index >= 0) select(group, index, false);
  });
  select(group, 0, false, false);
}

/**
 * A tab button for one panel.
 * @param {string} id
 * @param {Node[]} label
 */
function tabButton(id, label) {
  const button = document.createElement("button");
  button.type = "button";
  button.id = id;
  button.setAttribute("role", "tab");
  button.append(...label);
  return button;
}

/** @param {HTMLElement} root */
function enhanceTabs(root) {
  const panels = /** @type {HTMLElement[]} */ ([...root.querySelectorAll(":scope > .tb-tabs__panel")]);
  const title = root.querySelector(":scope > .tb-tabs__title");
  const list = document.createElement("div");
  list.className = "tb-tabs__list";
  list.setAttribute("role", "tablist");
  if (title) list.setAttribute("aria-labelledby", title.id);
  else list.setAttribute("aria-label", "Views");
  const tabs = panels.map((panel) => {
    const label = panel.querySelector(":scope > .tb-tabs__label");
    const nodes = label ? [...label.cloneNode(true).childNodes] : [document.createTextNode(panel.id)];
    const tab = tabButton(`${panel.id}-tab`, nodes);
    tab.className = "tb-tabs__tab";
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tab.id);
    list.append(tab);
    return tab;
  });
  panels[0].before(list);
  root.classList.add("is-enhanced");
  wire({ root, tabs, panels });
}

/** @param {HTMLElement} root */
function enhanceSteps(root) {
  const panels = /** @type {HTMLElement[]} */ ([...root.querySelectorAll(":scope > .tb-steps__panel")]);
  const overview = /** @type {HTMLElement | null} */ (root.querySelector(":scope > .tb-steps__overview"));
  if (!overview) return;
  overview.setAttribute("role", "tablist");
  const stages = /** @type {HTMLElement[]} */ ([...overview.children]);
  const tabs = stages.map((stage, index) => {
    const link = stage.querySelector("a");
    const name = link ? [...link.childNodes] : [];
    const number = document.createElement("span");
    number.className = "tb-steps__count";
    number.textContent = String(index + 1);
    const tab = tabButton(`${panels[index].id}-tab`, [number, ...name]);
    tab.className = "tb-steps__tab";
    stage.setAttribute("role", "presentation");
    if (link) link.replaceWith(tab);
    else stage.append(tab);
    panels[index].setAttribute("role", "tabpanel");
    panels[index].setAttribute("aria-labelledby", tab.id);
    return tab;
  });

  const nav = document.createElement("div");
  nav.className = "tb-steps__nav";
  const previous = document.createElement("button");
  previous.type = "button";
  previous.className = "tb-steps__move tb-steps__move--previous";
  const next = document.createElement("button");
  next.type = "button";
  next.className = "tb-steps__move tb-steps__move--next";
  nav.append(previous, next);
  panels[panels.length - 1].after(nav);

  /** @type {Group} */
  const group = { root, tabs, panels };
  /** @param {number} index */
  group.onSelect = (index) => {
    stages.forEach((stage, i) => stage.toggleAttribute("data-done", i < index));
    const name = (/** @type {number} */ i) =>
      panels[i].querySelector(".tb-steps__label .tb-steps__name")?.textContent?.trim() || `Step ${i + 1}`;
    const first = index === 0;
    const final = index === panels.length - 1;
    if ((first && document.activeElement === previous) || (final && document.activeElement === next)) {
      tabs[index].focus();
    }
    previous.disabled = first;
    next.disabled = final;
    previous.textContent = first ? "Previous" : `Previous: ${name(index - 1)}`;
    next.textContent = final ? "Next" : `Next: ${name(index + 1)}`;
  };
  previous.addEventListener("click", () => select(group, Math.max(0, selected(group) - 1), false));
  next.addEventListener("click", () => select(group, Math.min(panels.length - 1, selected(group) + 1), false));
  root.classList.add("is-enhanced");
  wire(group);
}

/**
 * Select the panel holding the fragment target, for browsers without `beforematch`
 * on fragment navigation.
 */
function revealHash() {
  const id = decodeURIComponent(location.hash.slice(1));
  const target = id ? document.getElementById(id) : null;
  if (!target) return;
  const panel = target.closest(".tb-tabs__panel, .tb-steps__panel");
  const tab = panel ? document.getElementById(`${panel.id}-tab`) : null;
  if (tab && tab.getAttribute("aria-selected") !== "true") {
    tab.click();
    target.scrollIntoView();
  }
}

/** @type {WeakMap<Element, number>} */
const timers = new WeakMap();

/**
 * @param {HTMLElement} button
 * @param {boolean} ok
 */
function report(button, ok) {
  const tip = /** @type {HTMLElement | null} */ (button.nextElementSibling);
  clearTimeout(timers.get(button));
  button.removeAttribute("data-copied");
  button.removeAttribute("data-failed");
  if (tip) tip.textContent = "";
  void button.offsetWidth;
  button.setAttribute(ok ? "data-copied" : "data-failed", "");
  requestAnimationFrame(() => {
    if (tip) tip.textContent = ok ? "Copied" : "Copy failed";
  });
  timers.set(
    button,
    window.setTimeout(() => {
      button.removeAttribute("data-copied");
      button.removeAttribute("data-failed");
      if (tip) tip.textContent = "";
    }, 2000),
  );
}

/**
 * @param {HTMLElement} button
 * @param {Element} target
 */
async function copy(button, target) {
  const text = /** @type {HTMLElement} */ (target).innerText.replace(/\n$/, "");
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    report(button, true);
  } catch {
    report(button, false);
  }
}

function enhanceCopy() {
  for (const control of document.querySelectorAll("[data-tb-copy][hidden]")) {
    control.removeAttribute("hidden");
  }
  if ("CommandEvent" in window) {
    document.addEventListener(
      "command",
      (event) => {
        const command = /** @type {Event & { command: string, source: HTMLElement }} */ (event);
        if (command.command === "--copy" && event.target instanceof Element) {
          copy(command.source, event.target);
        }
      },
      true,
    );
    return;
  }
  document.addEventListener("click", (event) => {
    const button = /** @type {Element} */ (event.target).closest('button[command="--copy"]');
    if (!(button instanceof HTMLElement)) return;
    const target = document.getElementById(button.getAttribute("commandfor") || "");
    if (target) copy(button, target);
  });
}

for (const root of document.querySelectorAll("[data-tb-tabs]")) enhanceTabs(/** @type {HTMLElement} */ (root));
for (const root of document.querySelectorAll("[data-tb-steps]")) enhanceSteps(/** @type {HTMLElement} */ (root));
enhanceCopy();
revealHash();
addEventListener("hashchange", revealHash);
