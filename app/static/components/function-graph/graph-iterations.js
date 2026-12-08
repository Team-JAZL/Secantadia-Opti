// Present opt-in, keyboard-accessible navigation through completed solver updates.
export function createGraphIterations({ onToggle, onSelect } = {}) {
  const events = new AbortController();
  const element = document.createElement("section");
  element.className = "graph-iterations";
  element.setAttribute("aria-label", "Graph iterations");
  element.innerHTML = `
    <label class="graph-iterations__toggle"><input type="checkbox" disabled><span>Show iterations</span></label>
    <div class="graph-iterations__navigation" role="group" aria-label="Select graph iteration" hidden>
      <button type="button" data-step="previous" aria-label="Previous iteration">←</button>
      <label><span class="sr-only">Graph iteration</span><select aria-label="Graph iteration"></select></label>
      <button type="button" data-step="next" aria-label="Next iteration">→</button>
    </div>
    <p class="graph-iterations__message" role="status">Run a calculation to explore its steps.</p>`;
  const toggle = element.querySelector("input");
  const navigation = element.querySelector(".graph-iterations__navigation");
  const select = element.querySelector("select");
  const previous = element.querySelector("[data-step='previous']");
  const next = element.querySelector("[data-step='next']");
  const message = element.querySelector("p");
  let currentIndex = 0;
  let currentRows;
  // Forward explicit user choices; drawing and numerical state belong to the workspace.
  toggle.addEventListener("change", () => onToggle?.(toggle.checked), { signal: events.signal });
  select.addEventListener("change", () => onSelect?.(Number(select.value)), { signal: events.signal });
  previous.addEventListener("click", () => onSelect?.(currentIndex - 1), { signal: events.signal });
  next.addEventListener("click", () => onSelect?.(currentIndex + 1), { signal: events.signal });
  return {
    element,
    // Retain DOM focus and rebuild options only when the trace itself changes.
    update({ enabled = false, index = 0, rows = [], message: detail = "" } = {}) {
      currentIndex = index;
      toggle.checked = enabled;
      toggle.disabled = rows.length === 0;
      navigation.hidden = !enabled || rows.length === 0;
      if (currentRows !== rows) {
        currentRows = rows;
        select.replaceChildren();
        rows.forEach((row, position) => select.add(new Option(`Iteration ${row.iteration}`, String(position))));
      }
      select.value = String(index);
      select.title = `Completed update ${index + 1} of ${rows.length}`;
      previous.disabled = index <= 0;
      next.disabled = index >= rows.length - 1;
      message.textContent = !rows.length ? detail || "Calculate to explore completed method steps." : enabled ? detail : "Enable to explore each method step.";
    },
    // Remove event listeners and the owned control surface.
    destroy() { events.abort(); element.remove(); },
  };
}
