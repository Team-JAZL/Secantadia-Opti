import { icon } from "../../js/icons.js";

export function createAppHeader({ onTogglePanel, onToggleKeyboard, onAppearance, appearanceDialogId = "" } = {}) {
  const events = new AbortController();
  const element = document.createElement("div");
  element.className = "app-header";
  element.innerHTML = `
    <button class="app-header__menu" type="button" aria-label="Hide input panel" aria-expanded="true" aria-controls="workspace-panel">${icon("menu")}</button>
    <a class="app-header__brand" href="./" aria-label="Secantadia home">
      <svg class="app-header__logo" width="30" height="30" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <path d="M4 25C12 25 12 7 27 7" stroke="currentColor" stroke-width="1.8"/><path d="m6 29 20-26" stroke="currentColor" stroke-width="1.4"/>
        <circle cx="11" cy="22" r="3" class="app-header__logo-point" stroke="currentColor" stroke-width="1.8"/><circle cx="22" cy="8" r="3" class="app-header__logo-point" stroke="currentColor" stroke-width="1.8"/>
      </svg>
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
  if (appearanceDialogId) appearanceButton.setAttribute("aria-controls", appearanceDialogId);
  menu.addEventListener("click", () => onTogglePanel?.(), { signal: events.signal });
  keyboard.addEventListener("click", () => onToggleKeyboard?.(), { signal: events.signal });
  appearanceButton.addEventListener("click", () => onAppearance?.(), { signal: events.signal });
  
  return {
    element,
    appearanceButton,
    setAppearanceOpen(open) { appearanceButton.setAttribute("aria-expanded", String(open)); },
    update({ panelCollapsed, keyboardVisible }) {
      menu.setAttribute("aria-expanded", String(!panelCollapsed));
      menu.setAttribute("aria-label", panelCollapsed ? "Show input panel" : "Hide input panel");
      keyboard.setAttribute("aria-expanded", String(keyboardVisible));
      keyboard.setAttribute("aria-label", keyboardVisible ? "Close math keyboard" : "Open math keyboard");
      keyboard.classList.toggle("app-header__keyboard--active", keyboardVisible);
    },
    destroy() { events.abort(); element.remove(); },
  };
}
