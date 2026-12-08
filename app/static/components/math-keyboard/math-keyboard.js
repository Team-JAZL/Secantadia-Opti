// Build grouped mathematical keys and emit expression editing actions.
import { icon } from "../../js/icons.js";

// Insert.
const insert = (label, text = label, accessibleLabel = label) => ({ label, text, accessibleLabel, type: "insert" });
// Action.
const action = (name, iconName, accessibleLabel) => ({ type: name, iconName, accessibleLabel });

// Route structured templates through the component callback.
const math = (label, text, accessibleLabel = label) => ({ label, text, accessibleLabel, type: "math" });

const GROUPS = {

  numbers: { label: "123", name: "Numbers and common functions", keys: [
    insert("x"), insert("π", "pi", "pi"), insert("e"), insert("xⁿ", "^", "Power"),
    insert("x²", "^2", "Square"), insert("√", "sqrt(", "Square root"), insert("ln", "ln(", "Natural logarithm"), insert("exp", "exp(", "Exponential"),
    insert("sin", "sin("), insert("cos", "cos("), insert("("), insert(")"),
    math("a/b", "fraction", "Fraction template"), insert("1/x", "1/(", "Reciprocal"), insert("10ⁿ", "10^", "Power of ten"), insert("eⁿ", "e^", "Power of e"),
  ] },

  functions: { label: "f(x)", name: "Functions", keys: [
    insert("sin", "sin("), insert("cos", "cos("), insert("ln", "ln("), insert("exp", "exp("),
    insert("√x", "sqrt(", "Square root"), insert("x²", "^2", "Square"), insert("x³", "^3", "Cube"), insert("xⁿ", "^", "Power"),
    insert("eⁿ", "e^", "Power of e"), insert("10ⁿ", "10^", "Power of ten"), insert("1/x", "1/(", "Reciprocal"), insert("π", "pi", "pi"),
    insert("x"), insert("e"), insert("("), insert(")"),
  ] },

  symbols: { label: "( )", name: "Symbols and operators", keys: [
    insert("("), insert(")"), insert("π", "pi", "pi"), insert("e"),
    insert("+"), insert("−", "-", "Minus"), insert("×", "*", "Multiply"), insert("÷", "/", "Divide"),
    insert("xⁿ", "^", "Power"), math("a/b", "fraction", "Fraction template"), insert("√", "sqrt(", "Square root"), insert("."),
    insert("x"), math("Exit", "exit-group", "Exit group"), insert("1/x", "1/(", "Reciprocal"), insert("eⁿ", "e^", "Power of e"),
  ] },
};

const NUMPAD = [
  insert("7"), insert("8"), insert("9"), insert("×", "*", "Multiply"), insert("÷", "/", "Divide"),
  insert("4"), insert("5"), insert("6"), insert("+"), insert("−", "-", "Minus"),
  insert("1"), insert("2"), insert("3"), insert("^", "^", "Power"), action("backspace", "backspace", "Backspace"),
  insert("0"), insert("."), action("left", "left", "Move cursor left"), action("right", "right", "Move cursor right"), action("enter", "enter", "Open solver controls"),
];

// Create math keyboard.
export function createMathKeyboard({ onAction, onClose } = {}) {
  const events = new AbortController();
  const prefix = `math-keyboard-${crypto.randomUUID()}`;
  const element = document.createElement("div");
  element.className = "math-keyboard";
  element.innerHTML = `<div class="math-keyboard__inner"><div class="math-keyboard__toolbar"><div class="math-keyboard__tabs" role="tablist" aria-label="Keyboard groups"></div><span class="math-keyboard__hint">Insert into f(x)</span></div><div class="math-keyboard__keys"><div class="math-keyboard__functions" role="tabpanel"></div><div class="math-keyboard__numpad" role="group" aria-label="Numbers and editing"></div></div></div><button class="math-keyboard__close" type="button" aria-label="Close math keyboard">${icon("close")}</button>`;
  const tabs = element.querySelector(".math-keyboard__tabs");
  const functions = element.querySelector(".math-keyboard__functions");
  const numpad = element.querySelector(".math-keyboard__numpad");
  functions.id = `${prefix}-keys`;
  const tabButtons = new Map();

  // One delegated listener also covers keys replaced when changing groups.
  function makeKey(key) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `math-keyboard__key${key.type !== "insert" ? " math-keyboard__key--action" : ""}`;
    button.dataset.action = key.type;
    button.dataset.text = key.text || "";
    button.setAttribute("aria-label", key.accessibleLabel);
    if (key.iconName) button.innerHTML = icon(key.iconName);
    else button.textContent = key.label;
    return button;
  }

  // Activate.
  function activate(id) {
    for (const [key, button] of tabButtons) {
      button.setAttribute("aria-selected", String(key === id));
      button.tabIndex = key === id ? 0 : -1;
    }
    functions.setAttribute("aria-labelledby", `${prefix}-${id}`);
    functions.replaceChildren(...GROUPS[id].keys.map(makeKey));
  }

  for (const [id, group] of Object.entries(GROUPS)) {
    const button = document.createElement("button");
    button.type = "button";
    button.role = "tab";
    button.id = `${prefix}-${id}`;
    button.setAttribute("aria-controls", functions.id);
    button.setAttribute("aria-label", group.name);
    button.textContent = group.label;
    // Handle the click event and update local component state.
    button.addEventListener("click", () => activate(id), { signal: events.signal });
    // Handle the keydown event and update local component state.
    button.addEventListener("keydown", event => {
      const ids = Object.keys(GROUPS);
      let target;
      if (event.key === "ArrowRight") target = ids[(ids.indexOf(id) + 1) % ids.length];
      else if (event.key === "ArrowLeft") target = ids[(ids.indexOf(id) + ids.length - 1) % ids.length];
      else if (event.key === "Home") target = ids[0];
      else if (event.key === "End") target = ids.at(-1);
      if (!target) return;
      event.preventDefault(); activate(target); tabButtons.get(target).focus();
    }, { signal: events.signal });
    tabs.append(button);
    tabButtons.set(id, button);
  }
  
  numpad.append(...NUMPAD.map(makeKey));
  activate("numbers");
  // Handle the pointerdown event and update local component state.
  element.addEventListener("pointerdown", event => {
    if (event.target.closest(".math-keyboard__key")) event.preventDefault();
  }, { signal: events.signal });
  // Handle the click event and update local component state.
  element.addEventListener("click", event => {
    const button = event.target.closest(".math-keyboard__key");
    if (button) onAction?.({ type: button.dataset.action, text: button.dataset.text });
  }, { signal: events.signal });
  // Handle the click event and update local component state.
  element.querySelector(".math-keyboard__close").addEventListener("click", () => onClose?.(), { signal: events.signal });
  // Release the resources and state owned by this instance.
  return { element, destroy() { events.abort(); element.remove(); } };
}
