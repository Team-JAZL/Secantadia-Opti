export const DEFAULT_METHOD = "secant";
export const DEFAULT_PARAMETERS = Object.freeze({ x0: "2", x1: "3", tolerance: "0.000001", maxIterations: "50" });
export const PARAMETER_FIELDS = Object.freeze({
  x0: { label: "Initial guess x₀", hint: "First approximation", inputMode: "decimal" },
  x1: { label: "Initial guess x₁", hint: "Second approximation", inputMode: "decimal" },
  tolerance: { label: "Tolerance", hint: "Positive stopping tolerance", inputMode: "decimal" },
  maxIterations: { label: "Maximum iterations", hint: "Positive whole number", inputMode: "numeric" },
});
export const METHODS = Object.freeze({
  secant: {
    label: "Secant", description: "Find a root from two initial guesses. A derivative is not required.",
    fields: ["x0", "x1", "tolerance", "maxIterations"],
    iterationColumns: Object.freeze([
      { key: "iteration", label: "Iteration" },
      { key: "xi", label: "xᵢ" },
      { key: "xi1", label: "xᵢ₊₁" },
      { key: "fxi", label: "f(xᵢ)" },
      { key: "fxi1", label: "f(xᵢ₊₁)" },
      { key: "xi2", label: "xᵢ₊₂" },
      { key: "error", label: "|xᵢ₊₂ − xᵢ₊₁|", title: "Absolute change from the previous estimate to the new Secant estimate" },
      { key: "withinTolerance", label: "Tolerance" },
    ].map(column => Object.freeze(column))),
  },
  newton: {
    label: "Newton–Raphson", description: "Find a root from one initial guess using the function’s derivative.",
    fields: ["x0", "tolerance", "maxIterations"],
    iterationColumns: Object.freeze([
      { key: "iteration", label: "Iteration" },
      { key: "xi", label: "xᵢ" },
      { key: "fxi", label: "f(xᵢ)" },
      { key: "dfxi", label: "f′(xᵢ)" },
      { key: "xi1", label: "xᵢ₊₁" },
      { key: "error", label: "|xᵢ₊₁ − xᵢ|", title: "Absolute change from the previous estimate to the new Newton–Raphson estimate" },
      { key: "withinTolerance", label: "Tolerance" },
    ].map(column => Object.freeze(column))),
  },
});

export function createIterationColumns(method, tolerance) {
  if (!METHODS[method]) throw new Error("Unknown root-finding method.");
  return METHODS[method].iterationColumns.map(column => column.key === "withinTolerance"
    ? { ...column, label: String(tolerance), title: `TRUE when the absolute step is less than the tolerance ${tolerance}` }
    : { ...column });
}
