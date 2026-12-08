import { icon } from "../../js/icons.js";
import { formatValue } from "../../js/format-value.js";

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
    reveal() {
      element.querySelector(".result-summary__heading").focus({ preventScroll: true });
      element.scrollIntoView({ block: "nearest" });
    },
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
      element.querySelector(".result-summary__reason").textContent = result.stoppingReason;
      const warning = element.querySelector(".result-summary__warning");
      warning.hidden = !(result.residualWarning ?? (result.residualQuality?.below_tolerance === false));
      warning.textContent = warning.hidden ? "" : "Residual warning: |f(root)| is at or above tolerance." +
        (result.converged ? " A small step does not ensure a small residual." : "");
    },
    destroy() { element.remove(); },
  };
}
