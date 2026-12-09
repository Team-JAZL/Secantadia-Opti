// Store instance-local inputs, navigation, graph bounds and calculation state.
import { DEFAULT_METHOD, DEFAULT_PARAMETERS } from "../calculator/method-config.js";

// Return fresh default inputs and an empty calculation state.
export function defaultInputs() {
  return { latex: "", expression: null, expressionStatus: "empty", expressionMessage: null, method: DEFAULT_METHOD, parameters: { ...DEFAULT_PARAMETERS }, calculation: { status: "idle", result: null, message: "" } };
}

// Create isolated state with subscriptions and immutable snapshot replacement.
export function createWorkspaceState() {
  let state = {
    activePanel: "function", panelCollapsed: false, panelWidth: 386, iterationPanelWidth: 525,
    keyboardVisible: false, viewport: null, viewportChangeSource: "resize", ...defaultInputs(),
  };
  const listeners = new Set();
  return {
    // Return the current workspace state snapshot.
    get: () => state,
    // Apply the supplied values to this component or state instance.
    update(patch) {
      const previous = state;
      state = { ...state, ...patch };
      for (const listener of listeners) listener(state, previous);
    },
    // Register a change listener and return its unsubscribe callback.
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    // Release the resources and state owned by this instance.
    destroy() { listeners.clear(); },
  };
}
