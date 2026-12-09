// Build workspace branding and persistent panel, keyboard and appearance controls.
import { icon } from "../../js/icons.js";
import { stoneMarkup } from "../../js/encantadia-review.js";

// Create app header.
export function createAppHeader({ onTogglePanel, onToggleKeyboard, onAppearance, appearanceDialogId = "" } = {}) {
  const events = new AbortController();
  const element = document.createElement("div");
  element.className = "app-header";
  element.innerHTML = `
    <button class="app-header__menu" type="button" aria-label="Hide input panel" aria-expanded="true" aria-controls="workspace-panel">${icon("menu")}</button>
    <a class="app-header__brand" href="./" aria-label="Secantadia home">
      <span class="app-header__logo" aria-hidden="true"></span>
      <span>Secantadia</span>
    </a>
    <span class="app-header__description">Root-finding workspace</span>
    <div class="app-header__actions">
      <button class="app-header__appearance" type="button" aria-label="Appearance" aria-haspopup="dialog" aria-expanded="false">${icon("palette")}<span>Appearance</span></button>
      <button class="app-header__keyboard" type="button" aria-label="Close math keyboard" aria-expanded="true" aria-controls="workspace-keyboard">${icon("keyboard")}<span>Math keyboard</span></button>
    </div>`;
  const menu = element.querySelector(".app-header__menu");
  const keyboard = element.querySelector(".app-header__keyboard");
  const appearanceButton = element.querySelector(".app-header__appearance");
  const brandMark = element.querySelector(".app-header__logo");
  const brandScope = `brand-${crypto.randomUUID()}`;
  if (appearanceDialogId) appearanceButton.setAttribute("aria-controls", appearanceDialogId);
  // Handle the click event and update local component state.
  menu.addEventListener("click", () => onTogglePanel?.(), { signal: events.signal });
  // Handle the click event and update local component state.
  keyboard.addEventListener("click", () => onToggleKeyboard?.(), { signal: events.signal });
  // Handle the click event and update local component state.
  appearanceButton.addEventListener("click", () => onAppearance?.(), { signal: events.signal });
  
  return {
    element,
    appearanceButton,
    // Synchronize the home mark with the selected gem without replacing the link.
    setBrilyante(stone) {
      if (brandMark.dataset.stone === stone) return;
      brandMark.dataset.stone = stone;
      brandMark.innerHTML = stoneMarkup(stone, brandScope);
    },
    // Set appearance open.
    setAppearanceOpen(open) { appearanceButton.setAttribute("aria-expanded", String(open)); },
    // Apply the supplied values to this component or state instance.
    update({ panelCollapsed, keyboardVisible }) {
      menu.setAttribute("aria-expanded", String(!panelCollapsed));
      menu.setAttribute("aria-label", panelCollapsed ? "Show input panel" : "Hide input panel");
      keyboard.setAttribute("aria-expanded", String(keyboardVisible));
      keyboard.setAttribute("aria-label", keyboardVisible ? "Close math keyboard" : "Open math keyboard");
      keyboard.classList.toggle("app-header__keyboard--active", keyboardVisible);
    },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); element.remove(); },
  };
}
