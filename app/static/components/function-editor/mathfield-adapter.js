// Isolate the pinned MathLive component, commands and selection lifecycle.
import { MathfieldElement } from "../../vendor/mathlive/0.109.2/mathlive.min.mjs";
import { expressionToLatex } from "./expression-codec.js";

MathfieldElement.fontsDirectory = new URL("../../vendor/mathlive/0.109.2/fonts", import.meta.url).href;
MathfieldElement.soundsDirectory = null;
MathfieldElement.computeEngine = null;

// Create one editor document; input notifications never replace its content.
export function createMathfieldAdapter({ latex = "", onChange, onFocus } = {}) {
  const events = new AbortController();
  const field = new MathfieldElement();
  field.smartSuperscript = false;
  field.smartMode = false;
  field.smartFence = true;
  field.removeExtraneousParentheses = false;
  field.mathVirtualKeyboardPolicy = "manual";
  let configured = false;
  field.addEventListener("mount", () => {
    if (configured) return;
    configured = true;
    field.menuItems = [];
    field.inlineShortcuts = { ...field.inlineShortcuts, sqrt: "\\sqrt{#?}", exp: "\\exp", ln: "\\ln", pi: "\\pi" };
    field.keybindings = [...field.keybindings, { key: "alt+[ArrowRight]", ifMode: "math", command: "moveAfterParent" }];
  }, { signal: events.signal });
  field.setValue(latex, { silenceNotifications: true });
  let selection = structuredClone(field.selection);
  let lastLatex = field.getValue("latex");
  let destroyed = false;

  // Deduplicate native input and programmatic command notifications.
  function changed() {
    if (destroyed) return;
    selection = structuredClone(field.selection);
    const next = field.getValue("latex");
    if (next === lastLatex) return;
    lastLatex = next;
    onChange?.(next);
  }
  field.addEventListener("input", changed, { signal: events.signal });
  field.addEventListener("selection-change", () => { selection = structuredClone(field.selection); }, { signal: events.signal });
  field.addEventListener("focus", () => onFocus?.(), { signal: events.signal });

  // Preserve backend grouping when pasting a complete plain expression.
  field.addEventListener("paste", event => {
    const data = event.clipboardData;
    if (!data || data.types.includes("application/x-latex")) return;
    const text = data.getData("text/plain");
    if (!text || text.includes("\\")) return;
    let fragment;
    try { fragment = expressionToLatex(text); } catch { return; }
    event.preventDefault();
    field.insert(fragment, { format: "latex", selectionMode: "after" });
    changed();
  }, { signal: events.signal });

  // Restore an insertion point after an application keyboard or panel click.
  function focus() {
    if (field.hasFocus()) return;
    const saved = selection;
    field.focus();
    field.selection = saved;
  }

  // Run a library command through the same change path as physical typing.
  function command(value) { focus(); field.executeCommand(value); changed(); }

  // Insert documented templates and navigation commands without private DOM access.
  function insertMath(action) {
    const commands = {
      power: "moveToSuperscript", left: "moveToPreviousChar", right: "moveToNextChar",
      up: "moveUp", down: "moveDown", backspace: "deleteBackward", delete: "deleteForward",
      "exit-group": "moveAfterParent", "next-placeholder": "moveToNextPlaceholder", undo: "undo", redo: "redo",
    };
    if (commands[action]) { command(commands[action]); return; }
    const templates = {
      fraction: "\\frac{#?}{#?}", divide: "\\frac{#@}{#?}", sqrt: "\\sqrt{#0}",
      reciprocal: "\\frac{1}{#?}", sin: "\\sin\\left(#0\\right)", cos: "\\cos\\left(#0\\right)",
      tan: "\\tan\\left(#0\\right)", ln: "\\ln\\left(#0\\right)", log: "\\log\\left(#0\\right)",
      exp: "\\exp\\left(#0\\right)", abs: "\\operatorname{abs}\\left(#0\\right)",
      "power-e": "e^{#?}", "power-ten": "10^{#?}", square: "^{2}", cube: "^{3}",
    };
    if (!Object.hasOwn(templates, action)) throw new Error(`Unknown mathematical action: ${action}`);
    command(["insert", templates[action], { selectionMode: ["square", "cube"].includes(action) ? "after" : "placeholder" }]);
  }

  // Accept existing keyboard tokens and complete plain-expression insertions.
  function insertText(text) {
    const actions = { "^": "power", "^2": "square", "^3": "cube", "/": "divide", "sqrt(": "sqrt", "1/(": "reciprocal", "e^": "power-e", "10^": "power-ten" };
    for (const name of ["sin", "cos", "tan", "ln", "log", "exp", "abs"]) actions[`${name}(`] = name;
    if (actions[text]) { insertMath(actions[text]); return; }
    let fragment = ({ "*": "\\cdot", pi: "\\pi", "(": "\\left(", ")": "\\right)" })[text];
    if (fragment === undefined) {
      try { fragment = expressionToLatex(text); }
      catch {
        if (!["+", "-", "."].includes(text)) throw new Error("Insert a complete supported expression, or use insertMath() for a template.");
        fragment = text;
      }
    }
    command(["insert", fragment, { selectionMode: "after" }]);
  }

  return {
    element: field,
    getLatex: () => field.getValue("latex"),
    // Replace one document through a math-delimited fragment; 0.109.2 math-mode replacement can retain empty scripts.
    setLatex(value) {
      if (field.getValue("latex") === value) return;
      field.setValue(value ? `$${value}$` : "", { silenceNotifications: true, selectionMode: "after", mode: "text" });
      changed();
    },
    insertText, insertMath, focus,
    destroy() { destroyed = true; events.abort(); field.remove(); },
  };
}
