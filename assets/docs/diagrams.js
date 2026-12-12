// Draws each `figure.tb-diagram` from the Mermaid source the page already shows.
//
// The source text is the page's content with scripting off, and stays reachable
// after drawing in a "Diagram source" disclosure. The library is the pinned,
// vendored `mermaid.tiny.js` beside this module, fetched only by pages that have a
// diagram, so the site works offline and never calls a CDN.
//
// Colours come from the active theme's tokens, resolved through a probe element so
// Mermaid receives plain `rgb()` values. A change of scheme or theme redraws.

/**
 * @typedef {object} MermaidApi
 * @property {(config: object) => void} initialize
 * @property {(id: string, text: string) => Promise<{ svg: string }>} render
 */

const LIBRARY = new URL("./mermaid.tiny.js", import.meta.url).href;

/** @returns {Promise<MermaidApi>} */
function load() {
  const existing = /** @type {{ mermaid?: MermaidApi }} */ (/** @type {unknown} */ (window)).mermaid;
  if (existing) return Promise.resolve(existing);
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = LIBRARY;
    script.onload = () => {
      const api = /** @type {{ mermaid?: MermaidApi }} */ (/** @type {unknown} */ (window)).mermaid;
      if (api) resolve(api);
      else reject(new Error("mermaid did not load"));
    };
    script.onerror = () => reject(new Error(`could not load ${LIBRARY}`));
    document.head.append(script);
  });
}

/**
 * The computed value of a theme token, as a colour Mermaid can parse.
 * @param {HTMLElement} probe
 * @param {string} token
 */
function colour(probe, token) {
  probe.style.color = `var(${token})`;
  return getComputedStyle(probe).color;
}

function palette() {
  const probe = document.createElement("span");
  probe.hidden = true;
  document.body.append(probe);
  const paper = colour(probe, "--tb-paper");
  const ink = colour(probe, "--tb-ink");
  const soft = colour(probe, "--tb-ink-soft");
  const accent = colour(probe, "--tb-accent");
  const panel = colour(probe, "--tb-code-bg");
  const rule = colour(probe, "--tb-rule");
  probe.style.color = "";
  const font = getComputedStyle(document.body).fontFamily;
  probe.remove();
  return {
    darkMode: document.body.getAttribute("data-md-color-scheme") === "slate",
    background: paper,
    fontFamily: font,
    primaryColor: panel,
    primaryTextColor: ink,
    primaryBorderColor: accent,
    secondaryColor: panel,
    secondaryTextColor: ink,
    secondaryBorderColor: soft,
    tertiaryColor: paper,
    tertiaryTextColor: ink,
    tertiaryBorderColor: rule,
    lineColor: soft,
    textColor: ink,
    mainBkg: panel,
    nodeBorder: accent,
    clusterBkg: paper,
    clusterBorder: rule,
    edgeLabelBackground: paper,
    titleColor: ink,
    actorBkg: panel,
    actorBorder: accent,
    actorTextColor: ink,
    actorLineColor: soft,
    signalColor: ink,
    signalTextColor: ink,
    labelBoxBkgColor: panel,
    labelBoxBorderColor: rule,
    labelTextColor: ink,
    loopTextColor: ink,
    noteBkgColor: paper,
    noteBorderColor: rule,
    noteTextColor: ink,
    activationBkgColor: panel,
    activationBorderColor: accent,
    stateBkg: panel,
    stateLabelColor: ink,
    transitionColor: soft,
    transitionLabelColor: ink,
    compositeBackground: paper,
    compositeTitleBackground: panel,
    specialStateColor: soft,
  };
}

/** @param {HTMLElement} figure */
function prepare(figure) {
  const source = /** @type {HTMLElement | null} */ (figure.querySelector(":scope > .tb-diagram__source"));
  if (!source) return null;
  const text = source.textContent || "";
  const drawing = document.createElement("div");
  drawing.className = "tb-diagram__drawing";
  const details = document.createElement("details");
  details.className = "tb-diagram__text";
  const summary = document.createElement("summary");
  summary.textContent = "Diagram source";
  source.replaceWith(drawing);
  details.append(summary, source);
  drawing.after(details);
  return { figure, drawing, details, text };
}

const figures = [...document.querySelectorAll("figure[data-tb-diagram]")]
  .map((figure) => prepare(/** @type {HTMLElement} */ (figure)))
  .filter((entry) => entry !== null);

let drawn = "";
let round = 0;

async function draw() {
  const theme = palette();
  const key = JSON.stringify(theme);
  if (key === drawn) return;
  drawn = key;
  round += 1;
  const mermaid = await load();
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    theme: "base",
    themeVariables: theme,
    flowchart: { htmlLabels: false },
  });
  for (const [index, entry] of figures.entries()) {
    if (!entry) continue;
    try {
      const { svg } = await mermaid.render(`${entry.figure.id || "diagram"}-svg-${round}-${index}`, entry.text);
      entry.drawing.innerHTML = svg;
      const graphic = entry.drawing.querySelector("svg");
      if (graphic) {
        graphic.setAttribute("role", "img");
        graphic.removeAttribute("height");
        const natural = graphic.viewBox.baseVal.width;
        if (natural) graphic.style.minWidth = `${Math.min(natural, 720)}px`;
      }
      entry.figure.classList.add("is-drawn");
    } catch (error) {
      entry.figure.classList.remove("is-drawn");
      entry.drawing.textContent = "";
      entry.details.open = true;
      console.error(`diagram ${entry.figure.id}:`, error);
    }
  }
}

if (figures.length) {
  draw().catch((error) => console.error(error));
  const observer = new MutationObserver(() => {
    draw().catch((error) => console.error(error));
  });
  observer.observe(document.documentElement, { attributes: true });
  observer.observe(document.body, { attributes: true });
}
