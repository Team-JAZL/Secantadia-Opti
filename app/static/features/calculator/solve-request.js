// Copy only supported method parameters into public solver requests.
import { METHODS } from "./method-config.js";

// Keep adapter callers subject to the same public contract as generated controls.
export function createSolveRequest(payload) {
  const { expression, method, parameters } = payload || {};
  if (!Object.hasOwn(METHODS, method)) throw new Error("Unknown root-finding method.");
  if (typeof expression !== "string" || !expression.trim()) throw new Error("Enter a function before calculating.");
  if (!parameters || typeof parameters !== "object" || Array.isArray(parameters)) throw new Error("Solver parameters must be an object.");
  const fields = METHODS[method].fields;
  // Check entries against the required condition.
  if (Object.keys(payload).some(key => !["expression", "method", "parameters"].includes(key)) || Object.keys(parameters).some(key => !fields.includes(key))) {
    throw new Error("Only method-specific initial guesses and tolerance are accepted; client iteration limits are not supported.");
  }
  const values = {};
  for (const key of fields) {
    const value = parameters[key];
    if (!Number.isFinite(value)) throw new Error(`${key} must be a finite number.`);
    if (key === "tolerance" && value <= 0) throw new Error("Tolerance must be greater than zero.");
    values[key] = value;
  }
  return { expression, method, parameters: values };
}
