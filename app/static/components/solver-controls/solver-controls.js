// Build method-specific inputs, calculation actions and field validation.
import { METHODS, PARAMETER_FIELDS, DEFAULT_METHOD, DEFAULT_PARAMETERS } from "../../features/calculator/method-config.js";
import { icon } from "../../js/icons.js";
import { validateParameters } from "../../features/calculator/parameter-validation.js";

// Create solver controls.
export function createSolverControls({ onMethodChange, onParameterChange, onCalculate, onReset, onLoadSample } = {}) {
  const events = new AbortController();
  const prefix = `solver-${crypto.randomUUID()}`;
  const element = document.createElement("form");
  element.className = "solver-controls";
  element.noValidate = true;
  element.innerHTML = `
    <label class="solver-controls__label" for="${prefix}-method">Root-finding method</label>
    <select id="${prefix}-method" class="solver-controls__select"></select>
    <p class="solver-controls__description"></p>
    <div class="solver-controls__fields"></div>
    <div class="solver-controls__actions"><button class="solver-controls__calculate" type="submit">Calculate ${icon("arrow")}</button><button class="solver-controls__reset" type="button">Reset</button></div>
    <p class="solver-controls__connection">Solver backend not connected</p>
    <div class="solver-controls__sample"><button class="solver-controls__sample-button" type="button">${icon("table")} Load sample calculation</button><p>Replaces inputs with a recorded example for the selected method.</p></div>`;
  const select = element.querySelector("select");
  const description = element.querySelector(".solver-controls__description");
  const calculate = element.querySelector(".solver-controls__calculate");
  const connection = element.querySelector(".solver-controls__connection");
  const fields = new Map();
  for (const [value, method] of Object.entries(METHODS)) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = method.label;
    select.append(option);
  }
  for (const [key, field] of Object.entries(PARAMETER_FIELDS)) {
    const wrapper = document.createElement("div");
    wrapper.className = `solver-controls__field solver-controls__field--${key}`;
    const id = `${prefix}-${key}`;
    wrapper.innerHTML = `<label for="${id}"></label><input id="${id}" type="text" autocomplete="off" required aria-describedby="${id}-error"><p id="${id}-error" class="solver-controls__error" hidden></p>`;
    wrapper.querySelector("label").textContent = field.label;
    const input = wrapper.querySelector("input");
    input.inputMode = field.inputMode;
    input.title = field.hint;
    // Handle the input event and update local component state.
    input.addEventListener("input", () => onParameterChange?.(key, input.value), { signal: events.signal });
    fields.set(key, { wrapper, input, error: wrapper.querySelector("p") });
    element.querySelector(".solver-controls__fields").append(wrapper);
  }
  // Handle the change event and update local component state.
  select.addEventListener("change", () => onMethodChange?.(select.value), { signal: events.signal });
  // Handle the submit event and update local component state.
  element.addEventListener("submit", event => { event.preventDefault(); onCalculate?.(); }, { signal: events.signal });
  // Handle the keydown event and update local component state.
  element.addEventListener("keydown", event => {
    if (event.key !== "Enter" || event.isComposing || event.target.tagName !== "INPUT") return;
    event.preventDefault();
    // Map each input to its presentation value.
    const inputs = [...fields.values()].map(field => field.input).filter(input => !input.disabled);
    (inputs[inputs.indexOf(event.target) + 1] || calculate).focus();
  }, { signal: events.signal });
  // Handle the click event and update local component state.
  element.querySelector(".solver-controls__reset").addEventListener("click", () => onReset?.(), { signal: events.signal });
  // Handle the click event and update local component state.
  element.querySelector(".solver-controls__sample-button").addEventListener("click", () => onLoadSample?.(), { signal: events.signal });

  // Apply the supplied values to this component or state instance.
  function update({ method = DEFAULT_METHOD, parameters = DEFAULT_PARAMETERS, calculation = {} } = {}) {
    select.value = method;
    description.textContent = METHODS[method].description;
    for (const [key, { wrapper, input }] of fields) {
      const visible = METHODS[method].fields.includes(key);
      wrapper.hidden = !visible;
      input.disabled = !visible;
      if (input.value !== parameters[key]) input.value = parameters[key];
    }
    calculate.disabled = calculation.status === "loading";
    calculate.firstChild.textContent = calculation.status === "loading" ? "Calculating… " : "Calculate ";
  }
  update();
  return {
    element,
    update,
    // Reflect the available backend capability in the component guidance.
    setConnected(connected) { connection.hidden = connected; },
    // Show method field errors and update their accessible invalid state.
    setErrors(errors = {}) {
      for (const [key, { input, error }] of fields) {
        error.textContent = errors[key] || "";
        error.hidden = !errors[key];
        input.setAttribute("aria-invalid", String(Boolean(errors[key])));
      }
    },
    validate: validateParameters,
    // Focus the first numeric field with a visible validation error.
    focusFirstError() { [...fields.values()].find(({ error }) => !error.hidden)?.input.focus(); },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); element.remove(); },
  };
}
