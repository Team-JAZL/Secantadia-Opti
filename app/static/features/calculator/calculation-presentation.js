// Bind one calculation snapshot to table columns and empty states.
import { createIterationColumns } from "./method-config.js";

// Keep generic adapters' explicit schemas; native solves use the method schema and the numeric tolerance in the submitted snapshot, never edited input text.
export function bindCalculationResult(result, snapshot) {
  return {
    ...result,
    columns: result.columns?.length ? result.columns : createIterationColumns(snapshot.method, snapshot.parameters.tolerance),
  };
}

// Iteration empty state.
export function iterationEmptyState({ status, result, message = "" }) {
  if (status === "success" && result) {
    if (result.stopCode === "exact_zero" && result.iterations === 0) {
      return { title: "No updates required", message: "An initial guess evaluated to exactly zero. No iteration updates were required." };
    }
    return {
      title: "No completed updates",
      message: result.stoppingReason || "The solver returned no completed updates.",
    };
  }
  const states = {
    idle: { title: "No iterations yet", message: "Run a calculation to follow the method, one step at a time." },
    loading: { title: "Calculating…", message: "Waiting for the solver to return completed updates." },
    stale: { title: "Inputs changed", message: "Inputs changed. Run another calculation to see updated iterations." },
    unavailable: { title: "Solver unavailable", message: "Solver backend not connected." },
    invalid: { title: "Check your inputs", message: "Check your expression and solver parameters." },
    error: { title: "Calculation failed", message: "The calculation could not be completed." },
  };
  const empty = states[status] || states.idle;
  return { ...empty, message: message || empty.message };
}
