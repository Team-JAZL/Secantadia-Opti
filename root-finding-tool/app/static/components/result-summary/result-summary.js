import { icon } from "../../js/icons.js";

export function createResultSummary() {
  const element = document.createElement("section");
  element.className = "result-summary";
  element.setAttribute("aria-label", "Calculation result");
  element.setAttribute("aria-live", "polite");
  element.innerHTML = `<h3 class="result-summary__heading">Result</h3><div class="result-summary__empty">${icon("graph")}<p></p></div><div class="result-summary__values" hidden><p class="result-summary__status"></p><dl></dl><p class="result-summary__reason"></p></div>`;
  const empty = element.querySelector(".result-summary__empty");
  const values = element.querySelector(".result-summary__values");
  return {
    element,
    update({ status = "idle", result = null, message = "" } = {}) {
      const hasResult = status === "success" && result;
      empty.hidden = Boolean(hasResult);
      values.hidden = !hasResult;
      element.dataset.status = status;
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
        detail.textContent = String(value);
        list.append(term, detail);
      }
      element.querySelector(".result-summary__reason").textContent = result.stoppingReason;
    },
    destroy() { element.remove(); },
  };
}
