// Build the appearance dialog and preserve keyboard focus during changes.
import { MODES, PANEL_POSITIONS, DENSITIES } from "../../appearance/appearance-config.js";
import { mountBrilyantes } from "../../js/encantadia-review.js";
import { icon } from "../../js/icons.js";

// Create appearance settings.
export function createAppearanceSettings({ preferences, onChange, onReset, onClose } = {}) {
  const events = new AbortController();
  const id = `appearance-${crypto.randomUUID()}`;
  const element = document.createElement("dialog");
  element.className = "appearance-settings";
  element.id = id;
  element.setAttribute("aria-labelledby", `${id}-title`);
  element.innerHTML = `
    <div class="appearance-settings__heading">
      <h2 id="${id}-title">Appearance</h2>
      <button type="button" class="appearance-settings__close" aria-label="Close appearance settings">${icon("close")}</button>
    </div>
    <div class="appearance-settings__body">
      <fieldset class="appearance-settings__field">
        <legend>Brilyantes</legend>
        <div class="brilyantes__choices"></div>
      </fieldset>
      <div class="appearance-settings__layout"></div>
    </div>
    <footer class="appearance-settings__footer"><button type="button" class="appearance-settings__reset">${icon("reset")} Reset appearance</button></footer>`;
  const crystals = mountBrilyantes(element.querySelector(".brilyantes__choices"), id, onChange, events.signal);
  const layout = element.querySelector(".appearance-settings__layout");
  const controls = [];
  let returnFocus;

  for (const [key, label, options] of [["mode", "Color mode", MODES], ["panelPosition", "Input panel position", PANEL_POSITIONS], ["density", "Density", DENSITIES]]) {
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
      button.addEventListener("click", () => onChange?.({ [key]: option.value }), { signal: events.signal });
      group.append(button);
      controls.push({ button, key, value: option.value });
    }
    fieldset.append(legend, group);
    layout.append(fieldset);
  }

  element.querySelector(".appearance-settings__close").addEventListener("click", () => element.close(), { signal: events.signal });
  element.querySelector(".appearance-settings__reset").addEventListener("click", () => onReset?.(), { signal: events.signal });
  element.addEventListener("close", () => {
    onClose?.();
    if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
    returnFocus = null;
  }, { signal: events.signal });

  // Synchronize each independent control with the saved appearance.
  function update(next) {
    crystals.update(next.element);
    for (const { button, key, value } of controls) button.setAttribute("aria-pressed", String(next[key] === value));
  }
  if (preferences) update(preferences);

  return {
    element,
    update,
    // Focus the current Brilyante while retaining the settings launcher for close.
    open(opener = document.activeElement) {
      if (element.open) return;
      returnFocus = opener;
      element.showModal();
      element.querySelector('.brilyante[aria-pressed="true"]')?.focus({ preventScroll: true });
    },
    // Close the settings dialog.
    close() { element.close(); },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); if (element.open) element.close(); element.remove(); returnFocus = null; },
  };
}
