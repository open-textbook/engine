import { UI_FONT } from "./frame.js";

function mount(parent: HTMLElement, holder: HTMLElement): void {
  (parent.querySelector(".fig-controls") || parent).append(holder);
}

/**
 * The options a slider takes.
 *
 * A TypeScript type: a `@param` on a destructured binding with a default is silently
 * ignored, and `tsc` strips the annotation when it emits.
 */
export type SliderOptions = {
  id?: string;
  label?: string;
  show?: boolean;
  unit?: string;
  name?: string;
  min?: number;
  max?: number;
  step?: number;
  value?: number;
  format?: (value: number) => string;
};

export type ToggleOptions = {
  id?: string;
  label?: string;
  name?: string;
  checked?: boolean;
};

export type Choice = { value: string | number; label: string };

export type ChooserOptions = {
  id?: string;
  label?: string;
  name?: string;
  choices?: Choice[];
  value?: string | number;
};

export type ButtonOptions = {
  id?: string;
  label?: string;
  name?: string;
  onClick?: (event?: Event) => unknown;
  pressed?: boolean;
};

export type FieldOptions = {
  id?: string;
  label?: string;
  name?: string;
  type?: string;
  value?: string;
  placeholder?: string;
  inputmode?: string;
};

export type TextareaOptions = {
  id?: string;
  label?: string;
  name?: string;
  rows?: number;
  value?: string;
  placeholder?: string;
};

/**
 * @returns {HTMLInputElement} the input, ready to read `.value` from.
 */
export function slider(parent: HTMLElement, options: SliderOptions = {}): HTMLInputElement {
  const {
    id = "",
    label = "",
    show = true,
    unit = "",
    name = "",
    min = 0,
    max = 1,
    step = 1,
    value = min,
    format,
  } = options;
  const holder = document.createElement("label");
  holder.className = "fig-control";
  holder.style.cssText = UI_FONT;
  holder.textContent = label ? `${label} ` : "";

  const input = document.createElement("input");
  input.type = "range";
  input.min = String(min);
  input.max = String(max);
  input.step = String(step);
  input.value = String(value);
  if (id) input.className = id;
  input.setAttribute("aria-label", name || label || id);

  if (!show) {
    holder.append(input);
    mount(parent, holder);
    return input;
  }

  const out = document.createElement("output");
  out.className = id ? `${id}-out` : "fig-out";
  const paint = (): void => {
    const number = format ? format(Number(input.value)) : input.value;
    out.textContent = unit ? `${number} ${unit}` : number;
  };

  holder.append(input, out);
  mount(parent, holder);
  input.addEventListener("input", paint);
  paint();
  return input;
}

export function toggle(parent: HTMLElement, options: ToggleOptions = {}): HTMLInputElement {
  const { id = "", label = "", name = "", checked = false } = options;
  const holder = document.createElement("label");
  holder.className = "fig-control";
  holder.style.cssText = UI_FONT;
  const input = document.createElement("input");
  input.type = "checkbox";
  input.checked = checked;
  if (id) input.className = id;
  input.setAttribute("aria-label", name || label || id);
  holder.append(input, document.createTextNode(label ? ` ${label}` : ""));
  mount(parent, holder);
  return input;
}

export function chooser(parent: HTMLElement, options: ChooserOptions = {}): HTMLSelectElement {
  const { id = "", label = "", name = "", choices = [], value } = options;
  const holder = document.createElement("label");
  holder.className = "fig-control";
  holder.style.cssText = UI_FONT;
  holder.textContent = label ? `${label} ` : "";
  const select = document.createElement("select");
  if (id) select.className = id;
  select.setAttribute("aria-label", name || label || id);
  for (const choice of choices) {
    const option = document.createElement("option");
    option.value = String(choice.value);
    option.textContent = choice.label;
    select.append(option);
  }
  if (value !== undefined) select.value = String(value);
  holder.append(select);
  mount(parent, holder);
  return select;
}

/**
 * @typedef {object} ButtonOptions
 * @property {string} [id]
 * @property {string} [label]  the visible words
 * @property {string} [name]  the accessible name, when it should say more
 * @property {(event?: Event) => unknown} [onClick]  a boolean return moves `aria-pressed`
 * @property {boolean} [pressed]  give it a boolean to get a **toggle button**
 */

/**
 * @type {(parent: HTMLElement, options?: ButtonOptions) => HTMLButtonElement}
 */
export function button(parent: HTMLElement, { id = "", label = "", name = "", onClick, pressed }: ButtonOptions = {}): HTMLButtonElement {
  const holder = document.createElement("span");
  holder.className = "fig-control";
  holder.style.cssText = UI_FONT;
  const el = document.createElement("button");
  el.type = "button";
  if (id) el.className = id;
  el.textContent = label;
  el.setAttribute("aria-label", name || label || id);
  if (pressed !== undefined) el.setAttribute("aria-pressed", String(Boolean(pressed)));
  if (onClick) {
    el.addEventListener("click", (event) => {
      const state = onClick(event);
      if (pressed !== undefined && typeof state === "boolean") {
        el.setAttribute("aria-pressed", String(state));
      }
    });
  }
  holder.append(el);
  mount(parent, holder);
  return el;
}

export function segmented(
  parent: HTMLElement,
  { id = "", label = "", name = "", choices = [], value }: ChooserOptions = {},
): HTMLFieldSetElement & { value: string } {
  const fieldset = document.createElement("fieldset");
  fieldset.className = "fig-control fig-segmented";
  fieldset.style.cssText = `${UI_FONT};border:0;margin:0;padding:0`;
  if (id) fieldset.classList.add(id);
  const legend = document.createElement("legend");
  legend.textContent = label;
  legend.style.cssText = `${UI_FONT};padding:0`;
  fieldset.append(legend);
  const groupName = name || id || `fig-seg-${Math.random().toString(36).slice(2, 8)}`;
  const inputs: HTMLInputElement[] = [];
  for (const choice of choices) {
    const item = document.createElement("label");
    item.className = "fig-segment";
    item.style.cssText = `${UI_FONT};display:inline-flex;align-items:center;gap:.25rem;margin-right:.6rem`;
    const input = document.createElement("input");
    input.type = "radio";
    input.name = groupName;
    input.value = String(choice.value);
    input.checked = value !== undefined && String(value) === String(choice.value);
    input.setAttribute("aria-label", choice.label);
    item.append(input, document.createTextNode(choice.label));
    fieldset.append(item);
    inputs.push(input);
  }
  Object.defineProperty(fieldset, "value", {
    get: () =>
      (fieldset.querySelector("input:checked") as HTMLInputElement | null || inputs[0] || { value: "" }).value,
    set: (next) => {
      for (const input of inputs) input.checked = String(input.value) === String(next);
    },
  });
  mount(parent, fieldset);
  return fieldset as HTMLFieldSetElement & { value: string };
}

export function field(parent: HTMLElement, { id = "", label = "", name = "", type = "text", value = "", placeholder = "", inputmode }: FieldOptions = {}): HTMLInputElement {
  const holder = document.createElement("label");
  holder.className = "fig-control";
  holder.style.cssText = UI_FONT;
  holder.textContent = label ? `${label} ` : "";
  const input = document.createElement("input");
  input.type = type;
  input.value = String(value);
  if (id) input.className = id;
  if (placeholder) input.placeholder = placeholder;
  input.setAttribute("aria-label", name || label || id);
  input.style.cssText = `${UI_FONT};max-width:8rem`;
  if (inputmode) input.setAttribute("inputmode", inputmode);
  else if (type === "number") input.setAttribute("inputmode", "decimal");
  holder.append(input);
  mount(parent, holder);
  return input;
}

export function textarea(
  parent: HTMLElement,
  { id = "", label = "", name = "", rows = 3, value = "", placeholder = "" }: TextareaOptions = {},
): HTMLTextAreaElement {
  const holder = document.createElement("label");
  holder.className = "fig-control";
  holder.style.cssText = `${UI_FONT};grid-column:1 / -1;display:block`;
  if (label) {
    const span = document.createElement("span");
    span.textContent = label;
    holder.append(span);
  }
  const input = document.createElement("textarea");
  input.rows = rows;
  input.value = String(value);
  if (id) input.className = id;
  if (placeholder) input.placeholder = placeholder;
  input.setAttribute("aria-label", name || label || id);
  input.style.cssText = `${UI_FONT};width:100%;margin-top:.25rem`;
  holder.append(input);
  mount(parent, holder);
  return input;
}
