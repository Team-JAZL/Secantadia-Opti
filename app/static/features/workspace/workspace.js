// Compose workspace components and manage panel layout and resizing.
import { createAppHeader } from "../../components/app-header/app-header.js";
import { createNavigationRail } from "../../components/navigation-rail/navigation-rail.js";
import { createFunctionEditor } from "../../components/function-editor/function-editor.js";
import { createSolverControls } from "../../components/solver-controls/solver-controls.js";
import { createFunctionGraph } from "../../components/function-graph/function-graph.js";
import { createMathKeyboard } from "../../components/math-keyboard/math-keyboard.js";
import { createResultSummary } from "../../components/result-summary/result-summary.js";
import { createIterationTable } from "../../components/iteration-table/iteration-table.js";
import { createWorkspaceState } from "./workspace-state.js";
import { createWorkspaceController } from "./workspace-controller.js";
import { createApi } from "../../js/api.js";
import { createAppearanceService } from "../../appearance/appearance-service.js";
import { createAppearanceSettings } from "../../components/appearance-settings/appearance-settings.js";
import { icon } from "../../js/icons.js";
import { atmosphereMarkup, mountQuickGuide } from "../../js/encantadia-review.js";

// Mount workspace.
export function mountWorkspace(container, { api = createApi(), appearance } = {}) {
  if (!container) throw new Error("Secantadia needs a mount container.");
  const events = new AbortController();
  const state = createWorkspaceState();
  const ownsAppearance = !appearance;
  const preferenceService = appearance || createAppearanceService();
  const controller = createWorkspaceController({ state, api, appearance: preferenceService });
  const { actions } = controller;
  const element = document.createElement("div");
  element.className = "workspace";
  element.innerHTML = `
    ${atmosphereMarkup}
    <header class="workspace__header"></header>
    <div class="workspace__workarea">
      <aside class="workspace__panel" id="workspace-panel" aria-label="Function panel">
        <div class="workspace__panel-heading"><h2 tabindex="-1">Function</h2><button class="workspace__panel-close" type="button" aria-label="Hide input panel" title="Hide workbench">${icon("close")}</button></div>
        <nav class="workspace__navigation" aria-label="Workspace panels"></nav>
        <div class="workspace__panel-body">
          <section class="workspace__view" data-panel="function" aria-label="Function editor"><div class="workspace__editor-slot"></div><div class="workspace__function-note">${icon("info")}<div><h3>Ready to find a root?</h3><p>Open Solver to choose a method and enter your starting guesses.</p><button type="button" class="workspace__open-solver">Open solver</button></div></div><div class="workspace__integration-note">Gaps in the curve show undefined values or possible breaks.</div></section>
          <section class="workspace__view" data-panel="solver" aria-label="Solver settings" hidden></section>
          <section class="workspace__view" data-panel="iterations" aria-label="Iteration history" hidden></section>
        </div>
        <div class="workspace__resize" role="separator" tabindex="0" aria-label="Resize input panel" aria-orientation="vertical" aria-valuemin="280" aria-valuemax="520" aria-valuenow="386"></div>
      </aside>
      <main class="workspace__graph" id="review-workspace" aria-labelledby="graph-title" tabindex="-1">
        <div class="workspace__graph-heading"><h1 id="graph-title">Function graph</h1><div class="workspace__graph-tools"></div></div>
        <div class="workspace__plot"></div>
        <div class="workspace__graph-options"></div>
      </main>
    </div>
    <section class="workspace__keyboard" id="workspace-keyboard" aria-label="Mathematical keyboard"></section>
  `;
  if (!api.capabilities.sampling) {
    element.querySelector(".workspace__integration-note").textContent = "Expression plotting is not connected in this workspace.";
  }
  const settings = createAppearanceSettings({ preferences: preferenceService.getPreferences(), onChange: actions.appearanceChange, onReset: actions.resetAppearance, onClose: actions.appearanceClosed });
  const header = createAppHeader({ onTogglePanel: actions.togglePanel, onToggleKeyboard: actions.toggleKeyboard, onAppearance: actions.openAppearance, appearanceDialogId: settings.element.id });
  const navigation = createNavigationRail({ onNavigate: actions.navigate });
  const editor = createFunctionEditor({ onChange: actions.expressionChange });
  const solver = createSolverControls({ onMethodChange: actions.methodChange, onParameterChange: actions.parameterChange, onCalculate: actions.calculate, onReset: actions.reset, onLoadSample: actions.loadSample });
  const graph = createFunctionGraph({ onViewportChange: actions.viewportChange, onIterationToggle: actions.showIterations, onIterationSelect: actions.selectIteration, onRetry: actions.retryPlot });
  const keyboard = createMathKeyboard({ onAction: actions.keyboardAction, onClose: actions.closeKeyboard });
  const summary = createResultSummary();
  const table = createIterationTable({ onSelect: actions.selectIteration });
  element.querySelector(".workspace__header").append(header.element);
  element.querySelector(".workspace__navigation").append(navigation.element);
  element.querySelector(".workspace__editor-slot").append(editor.element);
  element.querySelector('[data-panel="solver"]').append(solver.element, summary.element);
  element.querySelector('[data-panel="iterations"]').append(table.element);
  const plotControls = graph.element.querySelector(".function-graph__controls");
  const plotSettings = graph.element.querySelector(".function-graph__settings");
  const plotAnnotations = graph.element.querySelector(".function-graph__annotations");
  element.querySelector(".workspace__plot").append(graph.element);
  element.querySelector(".workspace__graph-tools").append(plotControls);
  element.querySelector(".workspace__graph-options").append(plotSettings, plotAnnotations);
  graph.element.querySelector(".function-graph__details").remove();
  const keyboardRegion = element.querySelector(".workspace__keyboard");
  keyboardRegion.append(keyboard.element);
  element.append(settings.element);
  const panel = element.querySelector(".workspace__panel");
  const panelHeading = element.querySelector(".workspace__panel-heading h2");
  const workarea = element.querySelector(".workspace__workarea");
  const resizeHandle = element.querySelector(".workspace__resize");
  const views = [...element.querySelectorAll(".workspace__view")];
  const panelNames = { function: "Function", solver: "Solver", iterations: "Iterations" };
  let lastActivePanel;
  let lastKeyboardVisible = false;
  let lastPanelCollapsed = false;
  let resizeDrag;
  let resizeFrame = 0;
  let pendingWidth;
  mountQuickGuide(element, summary.element, events.signal);

  // Apply preferences.
  function applyPreferences(preferences) {
    element.dataset.panelPosition = preferences.panelPosition;
    element.dataset.density = preferences.density;
    header.setBrilyante(preferences.element);
  }

  // Set layout.
  function setLayout(next) {
    if (next.panelCollapsed && !lastPanelCollapsed && panel.contains(document.activeElement)) element.querySelector(".app-header__menu").focus();
    if (!next.keyboardVisible && lastKeyboardVisible && keyboardRegion.contains(document.activeElement)) element.querySelector(".app-header__keyboard").focus();
    lastKeyboardVisible = next.keyboardVisible;
    lastPanelCollapsed = next.panelCollapsed;
    element.classList.toggle("workspace--panel-collapsed", next.panelCollapsed);
    element.classList.toggle("workspace--keyboard-closed", !next.keyboardVisible);
    element.dataset.activePanel = next.activePanel;
    element.style.setProperty("--panel-width", `${next.panelWidth}px`);
    element.style.setProperty("--iteration-panel-width", `${next.iterationPanelWidth}px`);
    panel.hidden = next.panelCollapsed;
    keyboardRegion.hidden = !next.keyboardVisible;
    if (lastActivePanel !== next.activePanel) {
      // Check entries against the required condition.
      const moveFocus = views.some(view => !view.hidden && view.contains(document.activeElement));
      for (const view of views) view.hidden = view.dataset.panel !== next.activePanel;
      panelHeading.textContent = panelNames[next.activePanel];
      panel.setAttribute("aria-label", `${panelNames[next.activePanel]} panel`);
      lastActivePanel = next.activePanel;
      if (moveFocus) panelHeading.focus({ preventScroll: true });
    }
    const range = getPanelWidthRange();
    resizeHandle.setAttribute("aria-valuemin", String(range.min));
    resizeHandle.setAttribute("aria-valuemax", String(range.max));
    resizeHandle.setAttribute("aria-valuenow", String(Math.round(panel.hidden ? (next.activePanel === "iterations" ? next.iterationPanelWidth : next.panelWidth) : panel.getBoundingClientRect().width)));
  }
  element.querySelector(".workspace__panel-close").addEventListener("click", actions.togglePanel, { signal: events.signal });
  // Handle the click event and update local component state.
  element.querySelector(".workspace__open-solver").addEventListener("click", () => actions.navigate("solver"), { signal: events.signal });
  // Get panel width range.
  function getPanelWidthRange() {
    const limit = state.get().activePanel === "iterations" ? 770 : 530;
    return { min: 280, max: Math.max(280, Math.min(limit, workarea.clientWidth - 260)) };
  }
  // Clamp width.
  function clampWidth(value) {
    const { min, max } = getPanelWidthRange();
    return Math.max(min, Math.min(max, value));
  }
  // Handle the pointerdown event and update local component state.
  resizeHandle.addEventListener("pointerdown", event => {
    if (event.button !== 0) return;
    resizeDrag = { x: event.clientX, width: panel.getBoundingClientRect().width, direction: element.dataset.panelPosition === "right" ? -1 : 1 };
    resizeHandle.setPointerCapture(event.pointerId);
    element.classList.add("workspace--resizing");
    event.preventDefault();
  }, { signal: events.signal });
  // Handle the pointermove event and update local component state.
  resizeHandle.addEventListener("pointermove", event => {
    if (!resizeDrag) return;
    pendingWidth = Math.round(clampWidth(resizeDrag.width + (event.clientX - resizeDrag.x) * resizeDrag.direction));
    // Run the callback for this operation.
    if (!resizeFrame) resizeFrame = requestAnimationFrame(() => { resizeFrame = 0; actions.resizePanel(pendingWidth); });
  }, { signal: events.signal });
  // Stop resize.
  const stopResize = () => { resizeDrag = null; element.classList.remove("workspace--resizing"); };
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) resizeHandle.addEventListener(event, stopResize, { signal: events.signal });
  // Handle the keydown event and update local component state.
  resizeHandle.addEventListener("keydown", event => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const direction = element.dataset.panelPosition === "right" ? -1 : 1;
    const range = getPanelWidthRange();
    const width = event.key === "Home" ? range.min : event.key === "End" ? range.max : panel.getBoundingClientRect().width + (event.key === "ArrowLeft" ? -16 : 16) * direction;
    actions.resizePanel(clampWidth(width));
  }, { signal: events.signal });
  container.append(element);
  controller.connect({ header, navigation, editor, solver, graph, keyboard, summary, table, settings, setLayout, applyPreferences });
  // Run the callback for this operation.
  return () => {
    controller.destroy();
    events.abort();
    cancelAnimationFrame(resizeFrame);
    for (const component of [settings, header, navigation, editor, solver, graph, keyboard, summary, table]) component.destroy();
    if (ownsAppearance) preferenceService.destroy();
    state.destroy();
    element.remove();
  };
}
