// Define method defaults, visible parameters and invariant iteration columns.
export const DEFAULT_METHOD = "secant";
export const DEFAULT_PARAMETERS = Object.freeze({ x0: "2", x1: "3", tolerance: "0.000001" });
export const PARAMETER_FIELDS = Object.freeze({
  x0: { label: "Initial guess x₀", hint: "First approximation", inputMode: "decimal" },
  x1: { label: "Initial guess x₁", hint: "Second approximation", inputMode: "decimal" },
  tolerance: { label: "Tolerance", hint: "Positive tolerance; absolute step ≤ tolerance", inputMode: "decimal" },
});
export const METHODS = Object.freeze({
  secant: {
    label: "Secant", description: "Find a root from two initial guesses. A derivative is not required.",
    fields: ["x0", "x1", "tolerance"],
    iterationColumns: Object.freeze([
      { key: "iteration", label: "Iteration" },
      { key: "xi", label: "xᵢ" },
      { key: "xi1", label: "xᵢ₊₁" },
      { key: "fxi", label: "f(xᵢ)" },
      { key: "fxi1", label: "f(xᵢ₊₁)" },
      // Identify the new estimate without coupling table styling to this method.
      { key: "xi2", label: "xᵢ₊₂", role: "estimate" },
      { key: "error", label: "|xᵢ₊₂ − xᵢ₊₁|", title: "Absolute change from the previous estimate to the new Secant estimate" },
      { key: "withinTolerance", label: "Tolerance" },
    // Map each input to its presentation value.
    ].map(column => Object.freeze(column))),
  },
  newton: {
    label: "Newton–Raphson", description: "Find a root from one initial guess using the function’s derivative.",
    fields: ["x0", "tolerance"],
    iterationColumns: Object.freeze([
      { key: "iteration", label: "Iteration" },
      { key: "xi", label: "xᵢ" },
      { key: "fxi", label: "f(xᵢ)" },
      { key: "dfxi", label: "f′(xᵢ)" },
      // Identify the new estimate without coupling table styling to this method.
      { key: "xi1", label: "xᵢ₊₁", role: "estimate" },
      { key: "error", label: "|xᵢ₊₁ − xᵢ|", title: "Absolute change from the previous estimate to the new Newton–Raphson estimate" },
      { key: "withinTolerance", label: "Tolerance" },
    // Map each input to its presentation value.
    ].map(column => Object.freeze(column))),
  },
});

// Create iteration columns.
export function createIterationColumns(method, tolerance) {
  if (!METHODS[method]) throw new Error("Unknown root-finding method.");
  // Map each input to its presentation value.
  return METHODS[method].iterationColumns.map(column => column.key === "withinTolerance"
    ? { ...column, label: String(tolerance), title: `TRUE when the absolute step is less than or equal to the tolerance ${tolerance}` }
    : { ...column });
}
