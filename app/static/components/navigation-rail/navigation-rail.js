import { icon } from "../../js/icons.js";

export const PANEL_ITEMS = [
  { id: "function", label: "Function", icon: "function" },
  { id: "solver", label: "Solver", icon: "solver" },
  { id: "iterations", label: "Iterations", icon: "table" },
];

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
    button.addEventListener("click", () => onNavigate?.(item.id), { signal: events.signal });
    element.append(button);
    buttons.set(item.id, button);
  }
  return {
    element,
    setActive(activePanel) {
      for (const [id, button] of buttons) {
        button.classList.toggle("navigation-rail__item--active", id === activePanel);
        if (id === activePanel) button.setAttribute("aria-current", "page");
        else button.removeAttribute("aria-current");
      }
    },
    destroy() { events.abort(); element.remove(); },
  };
}
