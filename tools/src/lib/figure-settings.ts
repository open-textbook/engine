// The page-side readers run through `page.evaluate`, so each stands alone.
export type Control = {
  kind: "range" | "select" | "checkbox";
  index: number;
  min?: number;
  max?: number;
  step?: number;
  value?: number;
  values?: string[];
  checked?: boolean;
};

export type Override = { kind: Control["kind"]; index: number; value: number | string | boolean };

export function readControls(slug: string): Control[] {
  const figure = document.querySelector(`maths-figure[data-figure="${slug}"]`);
  if (!figure) return [];
  const out: unknown[] = [];
  for (const el of figure.querySelectorAll("input, select")) {
    const input = el as HTMLInputElement;
    if (input.tagName === "SELECT") {
      const select = input as unknown as HTMLSelectElement;
      out.push({
        kind: "select",
        index: [...figure.querySelectorAll("select")].indexOf(select),
        values: [...select.options].map((o) => o.value).slice(0, 8),
      });
    } else if (input.type === "range") {
      const ranges = [...figure.querySelectorAll('input[type="range"]')] as HTMLInputElement[];
      out.push({
        kind: "range",
        index: ranges.indexOf(input),
        min: Number(input.min),
        max: Number(input.max),
        step: Number(input.step) || 1,
        value: Number(input.value),
      });
    } else if (input.type === "checkbox") {
      const boxes = [...figure.querySelectorAll('input[type="checkbox"]')] as HTMLInputElement[];
      out.push({ kind: "checkbox", index: boxes.indexOf(input), checked: input.checked });
    }
  }
  return out as Control[];
}

export function applySetting(input: {
  slug: string;
  controls: Control[];
  overrides: Override[];
}): void {
  const { slug, controls, overrides } = input;
  const figure = document.querySelector(`maths-figure[data-figure="${slug}"]`);
  if (!figure) return;
  const ranges = [...figure.querySelectorAll('input[type="range"]')] as HTMLInputElement[];
  const selects = [...figure.querySelectorAll("select")] as unknown as HTMLSelectElement[];
  const boxes = [...figure.querySelectorAll('input[type="checkbox"]')] as HTMLInputElement[];
  for (const control of controls) {
    if (control.kind === "range" && control.value !== undefined) {
      const el = ranges[control.index];
      if (el) el.value = String(control.value);
    } else if (control.kind === "select" && control.values?.length) {
      const el = selects[control.index];
      if (el) el.value = control.values[0];
    } else if (control.kind === "checkbox" && control.checked !== undefined) {
      const el = boxes[control.index];
      if (el) el.checked = control.checked;
    }
  }
  for (const override of overrides) {
    const el =
      override.kind === "range"
        ? ranges[override.index as number]
        : override.kind === "select"
          ? (selects[override.index as number] as unknown as HTMLInputElement)
          : boxes[override.index as number];
    if (!el) continue;
    if (override.kind === "checkbox") el.checked = Boolean(override.value);
    else el.value = String(override.value);
  }
  for (const el of [...ranges, ...selects, ...boxes]) {
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }
}

export function readWorking(slug: string): unknown[] {
  const figure = document.querySelector(`maths-figure[data-figure="${slug}"]`);
  if (!figure) return [];
  const raw = figure.getAttribute("data-working");
  if (!raw) return [];
  try {
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function readoutText(slug: string): string {
  const figure = document.querySelector(`maths-figure[data-figure="${slug}"]`);
  if (!figure) return "";
  const live = figure.querySelector("[aria-live], .fig-out, .fig-readout");
  if (!live) return "";
  const clone = live.cloneNode(true) as HTMLElement;
  for (const sup of [...clone.querySelectorAll("sup")]) sup.replaceWith(`^${sup.textContent}`);
  for (const sub of [...clone.querySelectorAll("sub")]) sub.replaceWith(`_${sub.textContent}`);
  return (clone.textContent || "").trim();
}

export function settingsFor(controls: Control[], cap: number, defaultsOnly: boolean): Override[][] {
  if (defaultsOnly) return [[]];
  const settings: Override[][] = [[]];
  for (const control of controls) {
    const candidates: (number | string | boolean)[] = [];
    if (control.kind === "range" && control.min !== undefined && control.max !== undefined) {
      const { min, max, step = 1, value = min } = control;
      const snap = (n: number) => Math.round(n / step) * step;
      candidates.push(min, max);
      const mid = snap(min + (max - min) * 0.62);
      if (mid !== value && mid !== min && mid !== max) candidates.push(mid);
    } else if (control.kind === "select") {
      for (const option of (control.values || []).slice(1)) candidates.push(option);
    } else if (control.kind === "checkbox") {
      candidates.push(!control.checked);
    }
    for (const value of candidates) {
      if (settings.length >= cap) break;
      settings.push([{ kind: control.kind, index: control.index, value }]);
    }
  }
  return settings;
}
