import { BackendUnavailableError } from "../../js/api.js";
import { defaultInputs } from "./workspace-state.js";
import { createSampleCalculation } from "../calculator/sample-calculations.js";
import { METHODS, PARAMETER_FIELDS } from "../calculator/method-config.js";

export function createWorkspaceController({ state, api, appearance }) {
  let components;
  let unsubscribe;
  let unsubscribeAppearance;
  let solverRequest;
  let plotRequest;
  let plotTimer;
  let solverVersion = 0;
  let plotVersion = 0;
  let destroyed = false;

  function navigate(activePanel) { state.update({ activePanel, panelCollapsed: false }); }
  function invalidate(patch) {
    solverVersion++;
    solverRequest?.abort();
    const previous = state.get().calculation;
    const status = previous.result || previous.status === "stale" ? "stale" : "idle";
    components?.editor.setError("");
    components?.solver.setErrors({});
    state.update({ ...patch, calculation: { status, result: null, message: "" } });
  }
  function schedulePlot() {
    clearTimeout(plotTimer);
    plotRequest?.abort();
    const version = ++plotVersion;
    if (!api.capabilities.sampling) return;
    components.graph.setSeries([]);
    components.graph.setMarkers([]);
    const { expression, viewport } = state.get();
    if (!expression.trim()) { components.graph.setStatus("Enter a function to plot"); return; }
    if (!viewport) return;
    components.graph.setStatus("Waiting for function samples…");
    plotTimer = setTimeout(async () => {
      plotRequest = new AbortController();
      try {
        const data = await api.sample({ expression, viewport }, { signal: plotRequest.signal });
        if (destroyed || version !== plotVersion) return;
        components.graph.setSeries(data.series);
        components.graph.setMarkers(data.markers || []);
        components.graph.setStatus(data.series.some(item => item.points?.some(Boolean)) ? "" : "No plottable samples in this view");
        components.editor.setError("");
      } catch (error) {
        if (destroyed || version !== plotVersion || error.name === "AbortError") return;
        components.graph.setStatus(error.message || "Function plotting failed");
        components.editor.setError(error.message || "Could not plot this expression.");
      }
    }, 250);
  }
  async function calculate() {
    const current = state.get();
    const expressionMissing = !current.expression.trim();
    const validation = components.solver.validate(current.method, current.parameters);
    components.editor.setError(expressionMissing ? "Enter a function before calculating." : "");
    components.solver.setErrors(validation.errors);
    navigate(expressionMissing ? "function" : "solver");
    if (expressionMissing || !validation.valid) {
      state.update({ calculation: { status: "invalid", result: null, message: "Enter a function and check the highlighted fields in Solver." } });
      if (expressionMissing) components.editor.focus();
      else components.solver.focusFirstError();
      return;
    }
    const version = ++solverVersion;
    solverRequest?.abort();
    if (!api.capabilities.solver) {
      state.update({ calculation: { status: "unavailable", result: null, message: "Solver backend not connected. Your inputs are ready; no calculation has been run." } });
      return;
    }
    solverRequest = new AbortController();
    state.update({ calculation: { status: "loading", result: null, message: "" } });
    try {
      const result = await api.solve({ expression: current.expression, method: current.method, parameters: validation.values }, { signal: solverRequest.signal });
      if (destroyed || version !== solverVersion) return;
      state.update({ calculation: { status: "success", result, message: "" } });
    } catch (error) {
      if (destroyed || version !== solverVersion || error.name === "AbortError") return;
      state.update({ calculation: { status: error instanceof BackendUnavailableError ? "unavailable" : "error", result: null, message: error.message || "The solver request failed. Please try again." } });
    }
  }
  function render(next, previous = {}) {
    components.header.update(next);
    components.navigation.setActive(next.activePanel);
    components.setLayout(next);
    if (next.expression !== previous.expression) components.editor.setValue(next.expression);
    if (next.method !== previous.method || next.parameters !== previous.parameters || next.calculation !== previous.calculation) components.solver.update(next);
    if (next.calculation !== previous.calculation) {
      components.summary.update(next.calculation);
      const result = next.calculation.result;
      components.table.setData(result?.columns || [], result?.rows || [], next.calculation.status === "stale" ? "Inputs changed. Run another calculation to see updated iterations." : "", next.calculation.notice || "");
    }
    if (next.viewport !== previous.viewport) components.graph.setViewport(next.viewport);
    if (next.expression !== previous.expression || (next.viewport !== previous.viewport && (!previous.viewport || next.viewportChangeSource !== "resize"))) schedulePlot();
  }
  function renderAppearance(preferences) {
    components.applyPreferences(preferences);
    components.settings.update(preferences);
    components.graph.refreshAppearance();
  }
  const actions = {
    navigate,
    openAppearance() { components.settings.open(components.header.appearanceButton); components.header.setAppearanceOpen(true); },
    appearanceClosed() { components.header.setAppearanceOpen(false); },
    appearanceChange(partial) { appearance?.updatePreferences(partial); },
    resetAppearance() { appearance?.resetPreferences(); },
    togglePanel() { state.update({ panelCollapsed: !state.get().panelCollapsed }); },
    toggleKeyboard() { state.update({ keyboardVisible: !state.get().keyboardVisible }); },
    closeKeyboard() { state.update({ keyboardVisible: false }); },
    expressionChange(expression) { invalidate({ expression }); },
    methodChange(method) { invalidate({ method }); },
    parameterChange(key, value) {
      if (Object.hasOwn(PARAMETER_FIELDS, key)) invalidate({ parameters: { ...state.get().parameters, [key]: value } });
    },
    viewportChange(viewport, { source = "interaction" } = {}) { state.update({ viewport, viewportChangeSource: source }); },
    resizePanel(width) { state.update(state.get().activePanel === "iterations" ? { iterationPanelWidth: width } : { panelWidth: width }); },
    calculate,
    loadSample() {
      const current = state.get();
      const sample = createSampleCalculation(current.method);
      solverVersion++;
      solverRequest?.abort();
      components.editor.setError("");
      components.solver.setErrors({});
      state.update({
        activePanel: "solver", panelCollapsed: false,
        expression: sample.expression,
        parameters: { ...current.parameters, ...sample.parameters },
        calculation: { status: "success", source: "sample", result: sample.result, message: "", notice: `Sample data · ${METHODS[current.method].label}` },
      });
      components.summary.reveal();
    },
    reset() {
      solverVersion++;
      solverRequest?.abort();
      components.editor.setError("");
      components.solver.setErrors({});
      state.update(defaultInputs());
    },
    keyboardAction(action) {
      if (action.type === "enter") { navigate("solver"); return; }
      navigate("function");
      if (action.type === "insert") components.editor.insertText(action.text);
      else if (action.type === "backspace") components.editor.backspace();
      else if (action.type === "left") components.editor.moveCursor(-1);
      else if (action.type === "right") components.editor.moveCursor(1);
    },
  };
  return {
    actions,
    connect(mountedComponents) {
      components = mountedComponents;
      components.solver.setConnected(api.capabilities.solver);
      unsubscribe = state.subscribe(render);
      render(state.get());
      if (appearance) {
        unsubscribeAppearance = appearance.subscribe(renderAppearance);
        renderAppearance(appearance.getPreferences());
      }
    },
    destroy() {
      destroyed = true;
      solverVersion++; plotVersion++;
      clearTimeout(plotTimer);
      solverRequest?.abort(); plotRequest?.abort();
      unsubscribe?.();
      unsubscribeAppearance?.();
    },
  };
}
