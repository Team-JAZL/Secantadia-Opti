// Manage expression text, selection, keyboard insertion and validation messages.
export function createFunctionEditor({ value = "", onChange, onFocus } = {}) {
  const events = new AbortController();
  const id = `function-expression-${crypto.randomUUID()}`;
  const element = document.createElement("section");
  element.className = "function-editor";
  element.innerHTML = `
    <div class="function-editor__heading"><span class="function-editor__dot" aria-hidden="true"></span><label for="${id}">Function expression</label><span class="function-editor__notation" aria-hidden="true">f(x)</span></div>
    <div class="function-editor__input-wrap"><span class="function-editor__equals" aria-hidden="true">=</span><textarea id="${id}" class="function-editor__input" rows="2" placeholder="x^3 - 2*x - 5" spellcheck="false" autocapitalize="off" autocomplete="off" aria-describedby="${id}-help ${id}-error"></textarea></div>
    <p id="${id}-error" class="function-editor__error" role="status" hidden></p>
    <p id="${id}-help" class="function-editor__help">Use <code>*</code> to multiply and <code>^</code> for powers.</p>
    <p class="function-editor__examples-label">Try an expression</p>
    <div class="function-editor__examples"></div>
    <p class="function-editor__syntax">Also supports <code>cos(x)</code>, <code>e^x</code>, <code>exp(x)</code>, <code>sqrt(x)</code> and <code>ln(x)</code> when connected to a mathematical parser.</p>`;
  const input = element.querySelector("textarea");
  const error = element.querySelector(".function-editor__error");
  const errors = new Map();
  const syntax = element.querySelector(".function-editor__syntax");
  const disconnectedSyntax = syntax.textContent;
  const examples = element.querySelector(".function-editor__examples");
  input.value = value;
  let selection = { start: value.length, end: value.length };
  // Remember selection.
  const rememberSelection = () => { selection = { start: input.selectionStart, end: input.selectionEnd }; };
  // Changed.
  const changed = () => { rememberSelection(); onChange?.(input.value); };
  for (const event of ["select", "keyup", "click", "blur"]) input.addEventListener(event, rememberSelection, { signal: events.signal });
  input.addEventListener("input", changed, { signal: events.signal });
  // Handle the focus event and update local component state.
  input.addEventListener("focus", () => onFocus?.(), { signal: events.signal });

  // Focus the expression editor and restore the saved text selection.
  function restoreSelection() {
    input.focus({ preventScroll: true });
    input.setSelectionRange(selection.start, selection.end);
  }

  // Replace the selected expression text through the ordinary input event path.
  function insertText(text) {
    restoreSelection();
    input.setRangeText(text, selection.start, selection.end, "end");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  // Replace expression text and move the saved caret to its end.
  function setValue(nextValue) {
    if (input.value === nextValue) return;
    input.value = nextValue;
    selection = { start: nextValue.length, end: nextValue.length };
  }

  for (const expression of ["x^3 - 2*x - 5", "sin(x)", "ln(x)"]) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = expression;
    // Handle the click event and update local component state.
    button.addEventListener("click", () => {
      setValue(expression);
      restoreSelection();
      input.dispatchEvent(new Event("input", { bubbles: true }));
    }, { signal: events.signal });
    examples.append(button);
  }
  
  return {
    element,
    // Get value.
    getValue: () => input.value,
    // Reflect the available backend capability in the component guidance.
    setConnected(connected) {
      syntax.textContent = connected ? "Supports cos(x), e^x, exp(x), sqrt(x), ln(x), log(x), abs(x), implicit multiplication and scientific notation." : disconnectedSyntax;
    },
    setValue,
    insertText,
    focus: restoreSelection,
    // Delete the selected expression text or the preceding character.
    backspace() {
      restoreSelection();
      const start = selection.start === selection.end ? Math.max(0, selection.start - 1) : selection.start;
      input.setRangeText("", start, selection.end, "end");
      input.dispatchEvent(new Event("input", { bubbles: true }));
    },
    // Move the saved expression caret or collapse its selected range.
    moveCursor(direction) {
      const { start, end } = selection;
      const position = direction < 0 ? (start !== end ? start : Math.max(0, start - 1)) : (start !== end ? end : Math.min(input.value.length, end + 1));
      selection = { start: position, end: position };
      restoreSelection();
    },
    // Combine validation messages and update accessible expression error state.
    setError(message = "", source = "default") {
      if (!message && source === "default") errors.clear();
      else if (message) errors.set(source, message);
      else errors.delete(source);
      const visible = errors.get("solver") || errors.get("default") || errors.get("sampling") || "";
      error.textContent = visible;
      error.hidden = !visible;
      input.setAttribute("aria-invalid", String(Boolean(visible)));
    },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); element.remove(); },
  };
}
