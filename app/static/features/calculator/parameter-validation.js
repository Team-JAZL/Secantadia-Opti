// Validate complete decimal inputs and positive finite step tolerance.
import { METHODS } from "./method-config.js";

const DECIMAL = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;

// Validate parameters.
export function validateParameters(method, parameters) {
  const errors = {};
  const values = {};
  for (const key of METHODS[method].fields) {
    const raw = typeof parameters?.[key] === "string" ? parameters[key].trim() : "";
    const number = Number(raw);
    if (!DECIMAL.test(raw) || !Number.isFinite(number)) errors[key] = "Enter a finite decimal or scientific number.";
    else if (key === "tolerance" && number <= 0) errors[key] = "Tolerance must be greater than zero.";
    else values[key] = number;
  }
  return { errors, values, valid: Object.keys(errors).length === 0 };
}
