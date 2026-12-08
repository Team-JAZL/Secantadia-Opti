import { DEFAULT_METHOD, DEFAULT_PARAMETERS } from "../calculator/method-config.js";

export function defaultInputs() {
  return { expression: "", method: DEFAULT_METHOD, parameters: { ...DEFAULT_PARAMETERS }, calculation: { status: "idle", result: null, message: "" } };
}

export function createWorkspaceState() {
  let state = {
    activePanel: "function", panelCollapsed: false, panelWidth: 320, iterationPanelWidth: 320,
    keyboardVisible: true, viewport: null, viewportChangeSource: "resize", ...defaultInputs(),
  };
  const listeners = new Set();
  return {
    get: () => state,
    update(patch) {
      const previous = state;
      state = { ...state, ...patch };
      for (const listener of listeners) listener(state, previous);
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    destroy() { listeners.clear(); },
  };
}
