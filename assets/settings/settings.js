(() => {
  "use strict";

  const trigger = document.getElementById("tb-settings");
  const found = /** @type {HTMLDialogElement | null} */ (
    document.getElementById("tb-settings-dialog")
  );
  const shared = window.textbookPrefs;
  if (!trigger || !found || !shared) return;
  const dialog = found;
  const prefs = shared;

  function currentStyle() {
    return document.documentElement.getAttribute("data-style") || prefs.defaultStyle || "";
  }

  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") || prefs.defaultTheme;
  }

  /**
   * @param {string} name
   * @param {string} value
   */
  function check(name, value) {
    const input = /** @type {HTMLInputElement | null} */ (
      dialog.querySelector('input[name="' + name + '"][value="' + value + '"]')
    );
    if (input) input.checked = true;
  }

  function sync() {
    check("tb-scheme", prefs.scheme());
    check("tb-theme", currentTheme());
    check("tb-layout", currentStyle());
  }

  const status = document.getElementById("tb-settings-status");

  /** @param {HTMLInputElement} input */
  function describe(input) {
    const group = /** @type {HTMLElement | null} */ (input.closest("[data-setting]"));
    const label = input.closest("label");
    const title = label && label.querySelector(".tb-settings__option-title");
    if (!group || !title) return "";
    return group.dataset.setting + ": " + (title.textContent || "").trim() + ".";
  }

  /** @param {string} message */
  function announce(message) {
    if (!status) return;
    status.textContent = "";
    if (message) requestAnimationFrame(() => {
      status.textContent = message;
    });
  }

  function reset() {
    prefs.reset();
    sync();
    const chosen = /** @type {HTMLInputElement[]} */ (
      Array.from(dialog.querySelectorAll('input[type="radio"]:checked'))
    );
    announce(["Appearance reset.", ...chosen.map(describe)].join(" ").trim());
  }

  function open() {
    if (dialog.open) return;
    sync();
    announce("");
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    const first = /** @type {HTMLElement | null} */ (
      dialog.querySelector('input[type="radio"]:checked') || dialog.querySelector("button")
    );
    if (first) first.focus();
  }

  trigger.addEventListener("click", open);
  dialog.addEventListener("close", () => trigger.focus());
  dialog.addEventListener("change", (event) => {
    const input = /** @type {HTMLInputElement | null} */ (event.target);
    if (!input || input.type !== "radio") return;
    if (input.name === "tb-theme") prefs.setTheme(input.value);
    else if (input.name === "tb-layout" && prefs.setStyle) prefs.setStyle(input.value);
    else if (input.name === "tb-scheme") prefs.setScheme(input.value);
    else return;
    announce(describe(input));
  });
  const resetButton = document.getElementById("tb-settings-reset");
  if (resetButton) resetButton.addEventListener("click", reset);

  function refresh() {
    prefs.refresh();
    sync();
  }
  window.addEventListener("storage", (event) => {
    if (event.key === null || event.key.startsWith("textbooks:")) refresh();
  });
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) refresh();
  });
  // Safari ignores `closedby="any"`, so light dismissal is kept by pointer position there.
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    /**
     * @param {PointerEvent} event
     */
    const outside = (event) => {
      const rect = dialog.getBoundingClientRect();
      return (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      );
    };
    let pressedOutside = false;
    dialog.addEventListener("pointerdown", (event) => {
      pressedOutside = outside(event);
    });
    dialog.addEventListener("pointerup", (event) => {
      if (pressedOutside && outside(event)) dialog.close();
    });
  }

  sync();
  trigger.hidden = false;
})();
