// Coordinate workspace actions, result binding and stale request protection.
import { ApiRequestError, BackendUnavailableError } from "../../js/api.js";
import { defaultInputs } from "./workspace-state.js";
import { createSampleCalculation } from "../calculator/sample-calculations.js";
import { METHODS, PARAMETER_FIELDS } from "../calculator/method-config.js";
import { bindCalculationResult, iterationEmptyState } from "../calculator/calculation-presentation.js";
import { createCalculationIteration, calculationIterationRows } from "./calculation-iteration.js";
import { createWorkspacePlot } from "./workspace-plot.js";
import { decodeLatex, expressionToLatex } from "../../components/function-editor/expression-codec.js";

// Create workspace controller.
export function createWorkspaceController({ state, api, appearance }) {
  let components;
  let unsubscribe;
  let unsubscribeAppearance;
  let solverRequest;
  let plot;
  let solverVersion = 0;
  let destroyed = false;
  let iterationView = { enabled: false, index: 0 };

  // Open the selected workspace panel and restore it if collapsed.
  function navigate(activePanel) { state.update({ activePanel, panelCollapsed: false }); }
  // Cancel pending solver work and clear results when calculation inputs change.
  function invalidate(patch) {
    solverVersion++;
    solverRequest?.abort();
    const previous = state.get().calculation;
    const status = previous.result || previous.status === "stale" ? "stale" : "idle";
    components?.editor.setError("");
    components?.solver.setErrors({});
    state.update({ ...patch, calculation: { status, result: null, message: "" } });
  }
  // Validate current inputs and bind only the latest completed solver request.
  async function calculate() {
    if (destroyed) return;
    const editorSnapshot = components.editor.getSnapshot?.();
    if (editorSnapshot && (editorSnapshot.latex !== state.get().latex || editorSnapshot.status !== state.get().expressionStatus)) actions.expressionChange(editorSnapshot);
    const version = ++solverVersion;
    solverRequest?.abort();
    const current = state.get();
    const expressionMissing = current.expressionStatus !== "valid" || !current.expression;
    const validation = components.solver.validate(current.method, current.parameters);
    components.editor.setError(expressionMissing ? current.expressionMessage || "Enter a function before calculating." : "", "solver");
    components.solver.setErrors(validation.errors);
    navigate(expressionMissing ? "function" : "solver");
    if (expressionMissing || !validation.valid) {
      state.update({ calculation: { status: "invalid", result: null, message: "Enter a function and check the highlighted fields in Solver." } });
      if (expressionMissing) components.editor.focus();
      else components.solver.focusFirstError();
      return;
    }
    if (!api.capabilities.solver) {
      state.update({ calculation: { status: "unavailable", result: null, message: "Solver backend not connected. Your inputs are ready; no calculation has been run." } });
      return;
    }
    solverRequest = new AbortController();
    state.update({ calculation: { status: "loading", result: null, message: "" } });
    try {
      const result = await api.solve({ expression: current.expression, method: current.method, parameters: validation.values }, { signal: solverRequest.signal });
      if (destroyed || version !== solverVersion) return;
      const snapshot = { expression: current.expression, method: current.method, parameters: { ...validation.values } };
      state.update({ calculation: { status: "success", source: "solver", snapshot, result: bindCalculationResult(result, snapshot), message: "" } });
    } catch (error) {
      if (destroyed || version !== solverVersion || error.name === "AbortError") return;
      const expressionError = error instanceof ApiRequestError && (error.field === "expression" || error.code?.startsWith("expression_"));
      const fieldError = error instanceof ApiRequestError && METHODS[current.method].fields.includes(error.field);
      if (expressionError) {
        components.editor.setError(error.message, "solver");
        navigate("function");
        components.editor.focus();
      } else if (fieldError) {
        components.solver.setErrors({ [error.field]: error.message });
        navigate("solver");
        components.solver.focusFirstError();
      }
      state.update({ calculation: { status: expressionError || fieldError ? "invalid" : error instanceof BackendUnavailableError ? "unavailable" : "error", result: null, message: error.message || "The solver request failed. Please try again." } });
    }
  }
  // Bind one selected trace step without sampling the function or running another solve.
  function renderCalculationGraph(calculation) {
    const scene = createCalculationIteration(calculation, iterationView);
    plot.setCalculationMarkers(scene.markers);
    components.graph.setConstruction?.(scene.construction);
    components.graph.setIterationState?.(scene.controls);
    components.table.setSelection?.(iterationView.enabled && scene.controls.rows.length > 0, scene.controls.index);
  }
  // Apply changed workspace state to the owned components and graph.
  function render(next, previous = {}) {
    components.header.update(next);
    components.navigation.setActive(next.activePanel);
    components.setLayout(next);
    if (next.method !== previous.method || next.parameters !== previous.parameters || next.calculation !== previous.calculation) components.solver.update(next);
    if (next.calculation !== previous.calculation) {
      iterationView = { ...iterationView, index: 0 };
      components.summary.update(next.calculation);
      const result = next.calculation.result;
      const empty = iterationEmptyState(next.calculation);
      components.table.setData(result?.columns || [], result?.rows || [], empty.message, next.calculation.notice || "", empty.title);
      renderCalculationGraph(next.calculation);
    }
    if (next.viewport !== previous.viewport) components.graph.setViewport(next.viewport);
    if (next.expression !== previous.expression || next.expressionStatus !== previous.expressionStatus || (next.viewport !== previous.viewport && (!previous.viewport || next.viewportChangeSource !== "resize"))) {
      plot.schedule(next, { clear: next.expression !== previous.expression });
    }
  }
  // Apply preferences and redraw cached graph data in the selected palette.
  function renderAppearance(preferences) {
    components.applyPreferences(preferences);
    components.settings.update(preferences);
    components.graph.refreshAppearance();
  }
  const actions = {
    navigate,
    // Open appearance.
    openAppearance() { components.settings.open(components.header.appearanceButton); components.header.setAppearanceOpen(true); },
    // Appearance closed.
    appearanceClosed() { components.header.setAppearanceOpen(false); },
    // Appearance change.
    appearanceChange(partial) { appearance?.updatePreferences(partial); },
    // Reset appearance.
    resetAppearance() { appearance?.resetPreferences(); },
    // Toggle panel.
    togglePanel() { state.update({ panelCollapsed: !state.get().panelCollapsed }); },
    // Toggle keyboard.
    toggleKeyboard() { state.update({ keyboardVisible: !state.get().keyboardVisible }); },
    // Close keyboard.
    closeKeyboard() { state.update({ keyboardVisible: false }); },
    // Expression change.
    expressionChange(snapshot) {
      if (typeof snapshot === "string") snapshot = decodeLatex(expressionToLatex(snapshot));
      invalidate({ latex: snapshot.latex, expression: snapshot.expression, expressionStatus: snapshot.status, expressionMessage: snapshot.message });
    },
    // Method change.
    methodChange(method) { invalidate({ method }); },
    // Parameter change.
    parameterChange(key, value) {
      if (Object.hasOwn(PARAMETER_FIELDS, key)) invalidate({ parameters: { ...state.get().parameters, [key]: value } });
    },
    // Viewport change.
    viewportChange(viewport, { source = "interaction" } = {}) { state.update({ viewport, viewportChangeSource: source }); },
    // Repeat sampling with the current expression and viewport after a connection loss.
    retryPlot() { plot?.schedule(state.get()); },
    // Resize panel.
    resizePanel(width) { state.update(state.get().activePanel === "iterations" ? { iterationPanelWidth: width } : { panelWidth: width }); },
    // Enable method constructions only after an explicit graph setting change.
    showIterations(enabled) {
      const calculation = state.get().calculation;
      if (!calculationIterationRows(calculation).length) return;
      iterationView = { ...iterationView, enabled: Boolean(enabled) };
      renderCalculationGraph(calculation);
    },
    // Select a completed update by trace position, including its computed next estimate.
    selectIteration(index) {
      const calculation = state.get().calculation;
      const rows = calculationIterationRows(calculation);
      if (!iterationView.enabled || !Number.isSafeInteger(index) || index < 0 || index >= rows.length) return;
      iterationView = { ...iterationView, index };
      renderCalculationGraph(calculation);
    },
    calculate,
    // Replace inputs with a labelled reference preview and cancel pending solves.
    loadSample() {
      const current = state.get();
      const sample = createSampleCalculation(current.method);
      components.editor.setValue(sample.expression);
      const snapshot = components.editor.getSnapshot?.() || decodeLatex(expressionToLatex(sample.expression));
      solverVersion++;
      solverRequest?.abort();
      components.editor.setError("");
      components.solver.setErrors({});
      state.update({
        activePanel: "solver", panelCollapsed: false,
        latex: snapshot.latex, expression: snapshot.expression, expressionStatus: snapshot.status, expressionMessage: snapshot.message,
        parameters: { ...current.parameters, ...sample.parameters },
        calculation: { status: "success", source: "sample", result: sample.result, message: "", notice: `Sample data · ${METHODS[current.method].label}` },
      });
      components.summary.reveal();
    },
    // Restore default calculation inputs while preserving navigation and graph view.
    reset() {
      components.editor.setValue("");
      solverVersion++;
      solverRequest?.abort();
      components.editor.setError("");
      components.solver.setErrors({});
      state.update(defaultInputs());
    },
    // Route mathematical keyboard actions to the expression editor.
    keyboardAction(action) {
      if (action.type === "enter") { navigate("solver"); return; }
      navigate("function");
      if (action.type === "insert") components.editor.insertText(action.text);
      else if (action.type === "math") components.editor.insertMath(action.text);
      else if (action.type === "backspace") components.editor.backspace();
      else if (action.type === "left") components.editor.moveCursor(-1);
      else if (action.type === "right") components.editor.moveCursor(1);
    },
  };
  return {
    actions,
    // Attach components and subscribe to workspace and appearance updates.
    connect(mountedComponents) {
      components = mountedComponents;
      plot = createWorkspacePlot({ api, graph: components.graph, editor: components.editor });
      components.solver.setConnected(api.capabilities.solver);
      components.editor.setConnected?.(api.capabilities.solver || api.capabilities.sampling);
      const initial = state.get();
      if (initial.latex) components.editor.setLatex?.(initial.latex);
      else if (initial.expression) components.editor.setValue(initial.expression);
      unsubscribe = state.subscribe(render);
      render(state.get());
      if (appearance) {
        unsubscribeAppearance = appearance.subscribe(renderAppearance);
        renderAppearance(appearance.getPreferences());
      }
    },
    // Release the resources and state owned by this instance.
    destroy() {
      destroyed = true;
      solverVersion++;
      solverRequest?.abort(); plot?.destroy();
      unsubscribe?.();
      unsubscribeAppearance?.();
    },
  };
}
