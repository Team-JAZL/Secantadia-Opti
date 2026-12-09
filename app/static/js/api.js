// Adapt solver and sampling HTTP requests into validated workspace results.
import { createSolveRequest } from "../features/calculator/solve-request.js";
import { isSampleData, isSolverResult } from "./api-contracts.js";

export class BackendUnavailableError extends Error {
  // Initialize the unavailable capability error and its stable name.
  constructor(message) { super(message); this.name = "BackendUnavailableError"; }
}

export class ApiRequestError extends Error {
  // Initialize the error name and request failure metadata.
  constructor(message, { status, code, field, position } = {}) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.code = code;
    this.field = field;
    this.position = position;
  }
}

// URLs are explicit so standalone workspaces can still inject another adapter.
export function createApi({ solverUrl = null, samplingUrl = null } = {}) {
  // Send JSON and translate HTTP, network and response-contract failures.
  async function post(url, body, signal) {
    const payload = JSON.stringify(body);
    let response;
    try {
      response = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: payload, signal });
    } catch (error) {
      if (!(error instanceof TypeError) || signal?.aborted) throw error;
      throw new BackendUnavailableError("Cannot reach the Secantadia server. Make sure it is running, then try again.");
    }
    let data;
    try { data = await response.json(); }
    catch { throw new Error("The server returned an unreadable response."); }
    if (!response.ok) throw new ApiRequestError(typeof data?.error === "string" ? data.error : `Request failed (${response.status}).`, {
      status: response.status,
      code: typeof data?.code === "string" ? data.code : undefined,
      field: typeof data?.field === "string" ? data.field : undefined,
      position: Number.isSafeInteger(data?.position) ? data.position : undefined,
    });
    return data;
  }
  return {
    capabilities: Object.freeze({ solver: Boolean(solverUrl), sampling: Boolean(samplingUrl) }),
    // Submit a validated solve request with cancellation support.
    async solve(payload, { signal } = {}) {
      if (!solverUrl) throw new BackendUnavailableError("Solver backend not connected");
      const body = createSolveRequest(payload);
      const data = await post(solverUrl, body, signal);
      if (!isSolverResult(data, body.method)) {
        throw new Error("The solver response does not match the expected result format.");
      }
      return { ...data, columns: data.columns || [] };
    },
    // Request viewport samples and validate the returned graph data.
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
