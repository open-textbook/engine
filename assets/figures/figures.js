/**
 * @param {SVGSVGElement} svg
 */
function fitText(svg) {
  const box = svg.viewBox && svg.viewBox.baseVal;
  const hasBox = Boolean(box && box.width && box.height);
  const minX = hasBox ? box.x : 0;
  const minY = hasBox ? box.y : 0;
  const width = hasBox ? box.width : svg.clientWidth;
  const height = hasBox ? box.height : svg.clientHeight;
  if (!width || !height) return;
  const root = svg.getScreenCTM();
  if (!root || Math.abs(root.a * root.d - root.b * root.c) < 1e-12) return;
  const toSvg = root.inverse();
  const maxX = minX + width;
  const maxY = minY + height;
  for (const text of svg.querySelectorAll("text")) {
    if (text.ownerSVGElement !== svg) continue;
    const ctm = text.getScreenCTM();
    if (!ctm) continue;
    const m = toSvg.multiply(ctm);
    if (Math.abs(m.b) > 1e-6 || Math.abs(m.c) > 1e-6 || m.a <= 0 || m.d <= 0) continue;
    text.removeAttribute("textLength");
    let ink = text.getBBox();
    if (!ink.width) continue;
    const top = m.d * ink.y + m.f;
    const bottom = top + m.d * ink.height;
    const shift = top < minY ? minY - top : Math.min(0, maxY - bottom);
    if (shift) {
      const y = Number(text.getAttribute("y") || 0);
      text.setAttribute("y", String(y + shift / m.d));
      ink = text.getBBox();
    }
    const left = m.a * ink.x + m.e;
    const right = left + m.a * ink.width;
    const over = Math.max(0, minX - left) + Math.max(0, right - maxX);
    if (!over) continue;
    // Narrowing holds the anchor, so the ink moves in from whichever edge it crossed.
    text.setAttribute("textLength", String(Math.max(4, ink.width - over / m.a)));
    text.setAttribute("lengthAdjust", "spacingAndGlyphs");
  }
}
class MathsFigure extends HTMLElement {
  async connectedCallback() {
    const slug = (this.dataset.figure || "").trim();
    if (!/^[a-z0-9-]+$/.test(slug)) {
      this.textContent = `Invalid figure reference: ${slug}`;
      return;
    }
    const src = (this.dataset.figureSrc || "").trim();
    const file = /^[a-z0-9][a-z0-9.-]*\.js$/.test(src) ? src : `${slug}.js`;
    try {
      const mod = await import(`./${file}`);
      mod.mount(this);
      const figure = this.closest("figure");
      const caption = figure && figure.querySelector("[data-figure-caption]");
      if (caption && !caption.textContent.trim()) {
        const named = this.querySelector("svg[aria-label]");
        if (named) caption.textContent = named.getAttribute("aria-label") || "";
      }
      // Observe the **host**, not the `svg`: a figure that re-panels on a control replaces
      const fit = () => {
        for (const svg of this.querySelectorAll("svg")) fitText(svg);
      };
      fit();
      new MutationObserver(fit).observe(this, { childList: true, subtree: true });
    } catch (err) {
      this.textContent = `Figure failed to load: ${slug}`;
      console.error(err);
    }
  }
}

if (!customElements.get("maths-figure")) {
  customElements.define("maths-figure", MathsFigure);
}
