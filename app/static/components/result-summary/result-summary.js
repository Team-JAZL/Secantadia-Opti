// Present calculation status, signed residual, step outcome and update count.
import { icon } from "../../js/icons.js";
import { formatValue } from "../../js/format-value.js";
import { residualAssessment, residualWarningMessage } from "../../features/calculator/residual-diagnostics.js";

// Create result summary.
export function createResultSummary() {
  const element = document.createElement("section");
  element.className = "result-summary";
  element.setAttribute("aria-label", "Calculation result");
  element.setAttribute("aria-live", "polite");
  element.innerHTML = `<h3 class="result-summary__heading" tabindex="-1">Result</h3><p class="result-summary__notice" hidden></p><div class="result-summary__empty">${icon("graph")}<p></p></div><div class="result-summary__values" hidden><p class="result-summary__status"></p><dl></dl><p class="result-summary__reason"></p><p class="result-summary__warning" hidden></p></div>`;
  const empty = element.querySelector(".result-summary__empty");
  const values = element.querySelector(".result-summary__values");
  return {
    element,
    // Scroll the calculation summary into view after loading a preview.
    reveal() {
      element.querySelector(".result-summary__heading").focus({ preventScroll: true });
      element.scrollIntoView({ block: "nearest" });
    },
    // Apply the supplied values to this component or state instance.
    update({ status = "idle", result = null, message = "", notice = "" } = {}) {
      const hasResult = status === "success" && result;
      empty.hidden = Boolean(hasResult);
      values.hidden = !hasResult;
      element.dataset.status = status;
      const noticeElement = element.querySelector(".result-summary__notice");
      noticeElement.textContent = hasResult ? notice : "";
      noticeElement.hidden = !hasResult || !notice;
      if (!hasResult) {
        const messages = { idle: "Your root estimate will appear here after a calculation.", loading: "Waiting for the solver…", unavailable: "Solver backend not connected.", error: "The calculation could not be completed.", stale: "Inputs changed. Calculate again to see an updated result.", invalid: "Check your expression and solver parameters." };
        empty.querySelector("p").textContent = message || messages[status] || messages.idle;
        return;
      }
      element.querySelector(".result-summary__status").textContent = result.converged ? "Converged" : "Did not converge";
      element.querySelector(".result-summary__status").dataset.converged = String(result.converged);
      const list = element.querySelector("dl");
      list.replaceChildren();
      for (const [label, value] of [["Root estimate", result.root], ["f(root)", result.functionValue], ["Iterations", result.iterations]]) {
        const term = document.createElement("dt");
        const detail = document.createElement("dd");
        term.textContent = label;
        detail.textContent = formatValue(value);
        if (typeof value === "number") detail.title = String(value);
        list.append(term, detail);
      }
      if (Number.isFinite(result.computationTimeMs) && result.computationTimeMs >= 0) {
        const term = document.createElement("dt");
        const detail = document.createElement("dd");
        term.textContent = "Computation time";
        detail.className = "result-summary__time";
        detail.textContent = `${result.computationTimeMs.toFixed(6)} ms`;
        detail.title = `${result.computationTimeMs} ms. Measured on the server from function setup through solver completion, including derivative computation when needed. Excludes network, graph preparation and rendering.`;
        list.append(term, detail);
      }
      element.querySelector(".result-summary__reason").textContent = result.stoppingReason;
      const warning = element.querySelector(".result-summary__warning");
      warning.hidden = !(result.residualWarning ?? (residualAssessment(result) === false));
      warning.textContent = warning.hidden ? "" : residualWarningMessage(result);
    },
    // Release the resources and state owned by this instance.
    destroy() { element.remove(); },
  };
}
