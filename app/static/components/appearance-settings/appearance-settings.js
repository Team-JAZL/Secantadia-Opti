// Build the appearance dialog and preserve keyboard focus during changes.
import { ELEMENTS, MODES, PANEL_POSITIONS, DENSITIES } from "../../appearance/appearance-config.js";
import { icon } from "../../js/icons.js";

// Create appearance settings.
export function createAppearanceSettings({ preferences, onChange, onReset, onClose } = {}) {
  const events = new AbortController();
  const id = `appearance-${crypto.randomUUID()}`;
  const element = document.createElement("dialog");
  element.className = "appearance-settings";
  element.id = id;
  element.setAttribute("aria-labelledby", `${id}-title`);
  element.setAttribute("aria-describedby", `${id}-description`);
  element.innerHTML = `
    <div class="appearance-settings__heading"><div><h2 id="${id}-title">Appearance</h2><p id="${id}-description">An elemental palette. A workspace that feels like yours.</p></div><button type="button" class="appearance-settings__close" aria-label="Close appearance settings">${icon("close")}</button></div>
    <div class="appearance-settings__body"><div class="appearance-settings__presets"></div><div class="appearance-settings__layout"></div></div>
    <footer class="appearance-settings__footer"><span>Changes apply immediately</span><button type="button" class="appearance-settings__reset">${icon("reset")} Reset appearance</button></footer>`;
  const presets = element.querySelector(".appearance-settings__presets");
  const tiles = [];
  const layoutControls = [];
  let returnFocus;

  for (const mode of MODES) {
    const group = document.createElement("section");
    group.className = "appearance-settings__preset-group";
    const heading = document.createElement("h3");
    heading.textContent = `${mode.label} palettes`;
    const grid = document.createElement("div");
    grid.className = "appearance-settings__grid";
    grid.setAttribute("role", "group");
    grid.setAttribute("aria-label", `${mode.label} presets`);
    for (const item of ELEMENTS) {
      const button = document.createElement("button");
      button.className = "appearance-settings__preset";
      button.type = "button";
      button.dataset.preset = `${item.value}-${mode.value}`;
      button.setAttribute("aria-label", `${item.label} — ${mode.label}`);
      button.innerHTML = `<span class="appearance-settings__preview" data-appearance-preview aria-hidden="true"><span></span><span></span><span></span><span></span></span><span class="appearance-settings__preset-name"></span><span class="appearance-settings__preset-mode"></span><span class="appearance-settings__selected" aria-hidden="true">✓</span>`;
      const preview = button.querySelector("[data-appearance-preview]");
      preview.dataset.element = item.value;
      preview.dataset.mode = mode.value;
      button.querySelector(".appearance-settings__preset-name").textContent = item.label;
      button.querySelector(".appearance-settings__preset-mode").textContent = mode.label;
      // Handle the click event and update local component state.
      button.addEventListener("click", () => onChange?.({ element: item.value, mode: mode.value }), { signal: events.signal });
      grid.append(button);
      tiles.push({ button, element: item.value, mode: mode.value });
    }
    group.append(heading, grid);
    presets.append(group);
  }
  for (const [key, label, options] of [["panelPosition", "Input panel position", PANEL_POSITIONS], ["density", "Density", DENSITIES]]) {
    const fieldset = document.createElement("fieldset");
    fieldset.className = "appearance-settings__field";
    const legend = document.createElement("legend");
    legend.textContent = label;
    const group = document.createElement("div");
    group.className = "appearance-settings__segmented";
    for (const option of options) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = option.label;
      button.dataset.preference = key;
      button.dataset.value = option.value;
      // Handle the click event and update local component state.
      button.addEventListener("click", () => onChange?.({ [key]: option.value }), { signal: events.signal });
      group.append(button);
      layoutControls.push({ button, key, value: option.value });
    }
    fieldset.append(legend, group);
    element.querySelector(".appearance-settings__layout").append(fieldset);
  }
  // Handle the click event and update local component state.
  element.querySelector(".appearance-settings__close").addEventListener("click", () => element.close(), { signal: events.signal });
  // Handle the click event and update local component state.
  element.querySelector(".appearance-settings__reset").addEventListener("click", () => onReset?.(), { signal: events.signal });
  // Native dialog provides modal focus containment and Escape/cancel behavior.
  element.addEventListener("close", () => {
    onClose?.();
    if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
    returnFocus = null;
  }, { signal: events.signal });

  // Apply the supplied values to this component or state instance.
  function update(next) {
    for (const tile of tiles) tile.button.setAttribute("aria-pressed", String(tile.element === next.element && tile.mode === next.mode));
    for (const control of layoutControls) control.button.setAttribute("aria-pressed", String(next[control.key] === control.value));
  }
  if (preferences) update(preferences);
  return {
    element,
    update,
    // Open.
    open(opener = document.activeElement) {
      if (element.open) return;
      returnFocus = opener;
      element.showModal();
      element.querySelector('.appearance-settings__preset[aria-pressed="true"]')?.focus({ preventScroll: true });
    },
    // Close.
    close() { element.close(); },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); if (element.open) element.close(); element.remove(); returnFocus = null; },
  };
}
