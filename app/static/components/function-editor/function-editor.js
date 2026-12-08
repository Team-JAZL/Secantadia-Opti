// Compose an accessible structured editor and expose backend-safe snapshots.
import { createMathfieldAdapter } from "./mathfield-adapter.js";
import { decodeLatex, expressionToLatex } from "./expression-codec.js";

// Own component markup and validation; MathLive stays behind the adapter.
export function createFunctionEditor({ value = "", latex, onChange, onFocus } = {}) {
  const events = new AbortController();
  const id = `function-expression-${crypto.randomUUID()}`;
  const element = document.createElement("section");
  element.className = "function-editor";
  element.innerHTML = `
    <div class="function-editor__heading"><span class="function-editor__dot" aria-hidden="true"></span><label id="${id}-label" for="${id}">Function expression</label><span class="function-editor__notation" aria-hidden="true">f(x)</span></div>
    <div class="function-editor__input-wrap"><span class="function-editor__equals" aria-hidden="true">=</span></div>
    <p id="${id}-error" class="function-editor__error" role="status" hidden></p>
    <p id="${id}-help" class="function-editor__help">Type <code>^</code> for a power or <code>/</code> for a fraction. Use → at the end of a power to continue outside it. <kbd>Alt</kbd> + <kbd>→</kbd> exits a group.</p>
    <p class="function-editor__examples-label">Try an expression</p>
    <div class="function-editor__examples"></div>
    <p class="function-editor__syntax"></p>`;
  const error = element.querySelector(".function-editor__error");
  const syntax = element.querySelector(".function-editor__syntax");
  const errors = new Map();
  let snapshot = decodeLatex(latex ?? expressionToLatex(value));
  const adapter = createMathfieldAdapter({
    latex: snapshot.latex, onFocus,
    onChange(next) {
      snapshot = decodeLatex(next);
      errors.clear();
      showError();
      onChange?.({ ...snapshot });
    },
  });
  snapshot = decodeLatex(adapter.getLatex());
  const input = adapter.element;
  input.id = id;
  input.className = "function-editor__input";
  input.setAttribute("aria-label", "Function expression");
  input.setAttribute("aria-labelledby", `${id}-label`);
  input.setAttribute("aria-describedby", `${id}-help ${id}-error`);
  input.setAttribute("placeholder", "x³ − 2x − 5");
  element.querySelector(".function-editor__input-wrap").append(input);

  // Reserve error styling for explicit validation or unsupported completed notation.
  function showError() {
    const visible = errors.get("solver") || errors.get("default") || errors.get("sampling") || "";
    error.textContent = visible;
    error.hidden = !visible;
    input.setAttribute("aria-invalid", String(Boolean(visible)));
    element.dataset.status = snapshot.status;
  }
  showError();

  for (const expression of ["x^3 - 2*x - 5", "sin(x)", "ln(x)"]) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = expression;
    button.addEventListener("click", () => { adapter.setLatex(expressionToLatex(expression)); adapter.focus(); }, { signal: events.signal });
    element.querySelector(".function-editor__examples").append(button);
  }

  // Keep guidance meaningful in connected and standalone workspaces.
  function setConnected(connected) {
    syntax.textContent = `Supports sin, cos, tan, sqrt, ln, log, exp, abs, pi and e${connected ? "." : " when connected to a mathematical parser."} Functions use radians. Empty math templates stay editable.`;
  }
  setConnected(false);

  return {
    element,
    getLatex: adapter.getLatex,
    getValue: () => decodeLatex(adapter.getLatex()).expression,
    getSnapshot: () => decodeLatex(adapter.getLatex()),
    setLatex: adapter.setLatex,
    setValue: next => adapter.setLatex(expressionToLatex(next)),
    insertText: adapter.insertText,
    insertMath: adapter.insertMath,
    focus: adapter.focus,
    backspace: () => adapter.insertMath("backspace"),
    moveCursor: direction => adapter.insertMath(direction < 0 ? "left" : "right"),
    setConnected,
    setError(message = "", source = "default") {
      if (!message && source === "default") errors.clear();
      else if (message) errors.set(source, message);
      else errors.delete(source);
      showError();
    },
    destroy() { events.abort(); adapter.destroy(); element.remove(); },
  };
}
