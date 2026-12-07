export const DEFAULT_METHOD = "secant";
export const DEFAULT_PARAMETERS = Object.freeze({ x0: "2", x1: "3", tolerance: "0.000001", maxIterations: "50" });
export const PARAMETER_FIELDS = Object.freeze({
  x0: { label: "Initial guess x₀", hint: "First approximation", inputMode: "decimal" },
  x1: { label: "Initial guess x₁", hint: "Second approximation", inputMode: "decimal" },
  tolerance: { label: "Tolerance", hint: "Positive stopping tolerance", inputMode: "decimal" },
  maxIterations: { label: "Maximum iterations", hint: "Positive whole number", inputMode: "numeric" },
});
export const METHODS = Object.freeze({
  secant: { label: "Secant", description: "Find a root from two initial guesses. A derivative is not required.", fields: ["x0", "x1", "tolerance", "maxIterations"] },
  newton: { label: "Newton–Raphson", description: "Find a root from one initial guess using the function’s derivative.", fields: ["x0", "tolerance", "maxIterations"] },
});
