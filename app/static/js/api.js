import { createSolveRequest } from "../features/calculator/solve-request.js";

export class BackendUnavailableError extends Error {
  constructor(message) { super(message); this.name = "BackendUnavailableError"; }
}

// No endpoints exist in the prepared Flask app. Configure URLs here or inject an
// adapter into mountWorkspace once routes are implemented; never simulate results.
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
      if (!data || !Number.isFinite(data.root) || !Number.isFinite(data.functionValue) || !Number.isSafeInteger(data.iterations) || data.iterations < 0 || typeof data.converged !== "boolean" || typeof data.stoppingReason !== "string" || !Array.isArray(data.columns) || !Array.isArray(data.rows) || !data.columns.every(column => column && typeof column.key === "string" && typeof column.label === "string") || !data.rows.every(row => row && typeof row === "object" && !Array.isArray(row))) {
        throw new Error("The solver response does not match the expected result format.");
      }
      return data;
    },
    async sample(payload, { signal } = {}) {
      if (!samplingUrl) throw new BackendUnavailableError("Expression plotting is not connected yet");
      const data = await post(samplingUrl, payload, signal);
      if (!data || !Array.isArray(data.series) || !data.series.every(series => series && Array.isArray(series.points) && series.points.every(point => point === null || (point && Number.isFinite(point.x) && Number.isFinite(point.y)))) || (data.markers != null && (!Array.isArray(data.markers) || !data.markers.every(marker => marker && Number.isFinite(marker.x) && Number.isFinite(marker.y))))) {
        throw new Error("The plotting response does not match the expected series format.");
      }
      return data;
    },
  };
}
