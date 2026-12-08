// Build panel navigation and expose the active destination accessibly.
import { icon } from "../../js/icons.js";

export const PANEL_ITEMS = [
  { id: "function", label: "Function", icon: "function" },
  { id: "solver", label: "Solver", icon: "solver" },
  { id: "iterations", label: "Iterations", icon: "table" },
];

// Create navigation rail.
export function createNavigationRail({ onNavigate, items = PANEL_ITEMS } = {}) {
  const events = new AbortController();
  const element = document.createElement("div");
  element.className = "navigation-rail";
  const buttons = new Map();
  for (const item of items) {
    const button = document.createElement("button");
    button.className = "navigation-rail__item";
    button.type = "button";
    button.innerHTML = `${icon(item.icon)}<span></span>`;
    button.querySelector("span").textContent = item.label;
    button.setAttribute("aria-controls", "workspace-panel");
    // Handle the click event and update local component state.
    button.addEventListener("click", () => onNavigate?.(item.id), { signal: events.signal });
    element.append(button);
    buttons.set(item.id, button);
  }
  return {
    element,
    // Set active.
    setActive(activePanel) {
      for (const [id, button] of buttons) {
        button.classList.toggle("navigation-rail__item--active", id === activePanel);
        if (id === activePanel) button.setAttribute("aria-current", "page");
        else button.removeAttribute("aria-current");
      }
    },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); element.remove(); },
  };
}
