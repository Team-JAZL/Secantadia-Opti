import { METHODS, PARAMETER_FIELDS, DEFAULT_METHOD, DEFAULT_PARAMETERS } from "../../features/calculator/method-config.js";
import { icon } from "../../js/icons.js";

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
    input.addEventListener("input", () => onParameterChange?.(key, input.value), { signal: events.signal });
    fields.set(key, { wrapper, input, error: wrapper.querySelector("p") });
    element.querySelector(".solver-controls__fields").append(wrapper);
  }
  select.addEventListener("change", () => onMethodChange?.(select.value), { signal: events.signal });
  element.addEventListener("submit", event => { event.preventDefault(); onCalculate?.(); }, { signal: events.signal });
  element.querySelector(".solver-controls__reset").addEventListener("click", () => onReset?.(), { signal: events.signal });
  element.querySelector(".solver-controls__sample-button").addEventListener("click", () => onLoadSample?.(), { signal: events.signal });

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
    setConnected(connected) { connection.hidden = connected; },
    setErrors(errors = {}) {
      for (const [key, { input, error }] of fields) {
        error.textContent = errors[key] || "";
        error.hidden = !errors[key];
        input.setAttribute("aria-invalid", String(Boolean(errors[key])));
      }
    },
    validate(method, parameters) {
      const errors = {};
      const values = {};
      for (const key of METHODS[method].fields) {
        const raw = parameters[key].trim();
        const number = Number(raw);
        if (!raw || !Number.isFinite(number)) errors[key] = "Enter a finite number.";
        else if (key === "tolerance" && number <= 0) errors[key] = "Tolerance must be greater than zero.";
        else if (key === "maxIterations" && (!Number.isSafeInteger(number) || number <= 0)) errors[key] = "Enter a positive whole number.";
        else values[key] = number;
      }
      return { errors, values, valid: Object.keys(errors).length === 0 };
    },
    focusFirstError() { [...fields.values()].find(({ error }) => !error.hidden)?.input.focus(); },
    destroy() { events.abort(); element.remove(); },
  };
}
