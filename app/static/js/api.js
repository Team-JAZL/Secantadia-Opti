import { createSolveRequest } from "../features/calculator/solve-request.js";

export class BackendUnavailableError extends Error {
  constructor(message) { super(message); this.name = "BackendUnavailableError"; }
}

const finitePoint = point => point && Number.isFinite(point.x) && Number.isFinite(point.y);
const nullableNumber = value => value === null || Number.isFinite(value);

function isSolverResult(data) {
  if (!data || !nullableNumber(data.root) || !nullableNumber(data.functionValue)) return false;
  if (data.root === null && data.functionValue !== null) return false;
  if (typeof data.converged !== "boolean" || typeof data.stoppingReason !== "string") return false;
  if (data.converged && (!Number.isFinite(data.root) || !Number.isFinite(data.functionValue))) return false;
  if (!Number.isSafeInteger(data.iterations) || data.iterations < 0) return false;
  if (!Array.isArray(data.rows) || !data.rows.every(row => row && typeof row === "object" && !Array.isArray(row))) return false;
  if (data.columns != null && (!Array.isArray(data.columns) || !data.columns.every(column => column && typeof column.key === "string" && typeof column.label === "string"))) return false;
  if (data.initialPoints != null && (!Array.isArray(data.initialPoints) || !data.initialPoints.every(point => finitePoint(point) && ["x0", "x1"].includes(point.role)))) return false;
  const quality = data.residualQuality;
  if (quality != null && (!nullableNumber(quality.absolute_residual) || (quality.below_tolerance !== null && typeof quality.below_tolerance !== "boolean"))) return false;
  return true;
}

function isSampleData(data) {
  return data && Array.isArray(data.series) && data.series.every(series => series &&
    Array.isArray(series.points) && series.points.every(point => point === null || finitePoint(point))) &&
    (data.markers == null || (Array.isArray(data.markers) && data.markers.every(finitePoint)));
}

// URLs are explicit so standalone workspaces can still inject another adapter.
export function createApi({ solverUrl = null, samplingUrl = null } = {}) {
  async function post(url, body, signal) {
    const response = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify(body), signal });
    let data;
    try { data = await response.json(); }
    catch { throw new Error("The server returned an unreadable response."); }
    if (!response.ok) throw new Error(typeof data?.error === "string" ? data.error : `Request failed (${response.status}).`);
    return data;
  }
  return {
    capabilities: Object.freeze({ solver: Boolean(solverUrl), sampling: Boolean(samplingUrl) }),
    async solve(payload, { signal } = {}) {
      if (!solverUrl) throw new BackendUnavailableError("Solver backend not connected");
      const data = await post(solverUrl, createSolveRequest(payload), signal);
      if (!isSolverResult(data)) {
        throw new Error("The solver response does not match the expected result format.");
      }
      return { ...data, columns: data.columns || [] };
    },
    async sample(payload, { signal } = {}) {
      if (!samplingUrl) throw new BackendUnavailableError("Expression plotting is not connected yet");
      const data = await post(samplingUrl, payload, signal);
      if (!isSampleData(data)) {
        throw new Error("The plotting response does not match the expected series format.");
      }
      return data;
    },
  };
}
