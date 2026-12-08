import { METHODS } from "../features/calculator/method-config.js";
import { residualAssessment } from "../features/calculator/residual-diagnostics.js";

const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
const finitePoint = point => object(point) && Number.isFinite(point.x) && Number.isFinite(point.y);
const nullableNumber = value => value === null || Number.isFinite(value);

// JSON.parse can turn an overflowing JSON exponent into Infinity. Inspect all
// data, including optional diagnostics and internal row fields, before drawing.
export function isFiniteJson(value, depth = 0) {
  if (depth > 32) return false;
  if (value === null || typeof value === "string" || typeof value === "boolean") return true;
  if (typeof value === "number") return Number.isFinite(value);
  if (Array.isArray(value)) return value.every(item => isFiniteJson(item, depth + 1));
  return object(value) && Object.values(value).every(item => isFiniteJson(item, depth + 1));
}

function hasValidDiagnostics(data, method) {
  if (data.stopCode !== undefined && (typeof data.stopCode !== "string" || !data.stopCode)) return false;
  if (data.stopCode !== undefined && data.converged !== ["exact_zero", "tolerance"].includes(data.stopCode)) return false;
  if (data.stopCode === "exact_zero" && data.functionValue !== 0) return false;
  if (data.absoluteStep !== undefined && (!nullableNumber(data.absoluteStep) || data.absoluteStep < 0)) return false;
  if (data.residualWarning !== undefined && typeof data.residualWarning !== "boolean") return false;
  if (data.initialPoints !== undefined) {
    const roles = method === "newton" ? ["x0"] : ["x0", "x1"];
    if (!Array.isArray(data.initialPoints) || !data.initialPoints.every(point => finitePoint(point) && roles.includes(point.role))) return false;
    if (new Set(data.initialPoints.map(point => point.role)).size !== data.initialPoints.length) return false;
  }
  const quality = data.residualQuality;
  if (quality !== undefined && (!object(quality) || !nullableNumber(quality.absolute_residual) || quality.absolute_residual < 0 || (quality.below_tolerance !== null && typeof quality.below_tolerance !== "boolean"))) return false;
  if (quality !== undefined) {
    for (const key of ["reference_scale", "relative_residual"]) {
      if (quality[key] !== undefined && (!nullableNumber(quality[key]) || quality[key] < 0)) return false;
    }
    if (quality.satisfactory !== undefined && quality.satisfactory !== null && typeof quality.satisfactory !== "boolean") return false;
    if (data.residualWarning !== undefined && data.residualWarning !== (residualAssessment(data) === false)) return false;
  }
  return true;
}

function hasValidTrace(data, method) {
  const keys = METHODS[method]?.iterationColumns.map(column => column.key);
  if (keys && data.columns.length && (data.columns.length !== keys.length || data.columns.some((column, index) => column.key !== keys[index]))) return false;
  if (keys && !data.rows.every((row, index) => row.iteration === index && row.error >= 0 && keys.every(key => key === "withinTolerance" ? typeof row[key] === "boolean" : Number.isFinite(row[key])))) return false;
  if (keys && data.rows.length) {
    const last = data.rows.at(-1);
    if (data.root !== last[method === "secant" ? "xi2" : "xi1"]) return false;
    if (data.absoluteStep !== undefined && data.absoluteStep !== last.error) return false;
  } else if (data.absoluteStep !== undefined && data.absoluteStep !== null) return false;
  return true;
}

export function isSolverResult(data, method) {
  if (!object(data) || !isFiniteJson(data) || !nullableNumber(data.root) || !nullableNumber(data.functionValue)) return false;
  if (data.root === null && data.functionValue !== null) return false;
  if (typeof data.converged !== "boolean" || typeof data.stoppingReason !== "string") return false;
  if (data.converged && (data.root === null || data.functionValue === null)) return false;
  if (!Number.isSafeInteger(data.iterations) || data.iterations < 0) return false;
  if (!Array.isArray(data.rows) || data.iterations !== data.rows.length || !data.rows.every(object)) return false;
  if (!Array.isArray(data.columns) || !data.columns.every(column => object(column) && typeof column.key === "string" && typeof column.label === "string" && (column.title === undefined || typeof column.title === "string"))) return false;
  return hasValidDiagnostics(data, method) && hasValidTrace(data, method);
}

export function isSampleData(data) {
  return object(data) && isFiniteJson(data) && Array.isArray(data.series) && data.series.every(series => object(series) &&
    Array.isArray(series.points) && series.points.every(point => point === null || finitePoint(point))) &&
    (data.markers === undefined || (Array.isArray(data.markers) && data.markers.every(finitePoint)));
}
