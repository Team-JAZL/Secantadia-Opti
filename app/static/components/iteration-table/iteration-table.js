// Render method-supplied iteration rows with accessible overflow handling.
import { icon } from "../../js/icons.js";
import { formatValue } from "../../js/format-value.js";

// Create iteration table.
export function createIterationTable({ onSelect } = {}) {
  const events = new AbortController();
  const element = document.createElement("section");
  const headingId = `calculation-iterations-${crypto.randomUUID()}`;
  element.className = "iteration-table";
  element.innerHTML = `<p class="iteration-table__notice" hidden></p>
    <div class="iteration-table__empty">${icon("table")}<h3>No iterations yet</h3><p>Run a calculation to follow the method, one step at a time.</p></div>
    <h3 class="iteration-table__heading" id="${headingId}" hidden>Calculation iterations</h3>
    <div class="iteration-table__scroll" tabindex="0" role="region" aria-label="Iteration data" hidden>
      <table aria-labelledby="${headingId}"><thead></thead><tbody></tbody></table>
    </div>
    <p class="iteration-table__scroll-hint" hidden>Scroll horizontally to view all columns.</p>`;
  const empty = element.querySelector(".iteration-table__empty");
  const heading = element.querySelector(".iteration-table__heading");
  const scroll = element.querySelector(".iteration-table__scroll");
  const hint = element.querySelector(".iteration-table__scroll-hint");
  let resetScrollPending = false;
  let selectionEnabled = false;
  // Keep native buttons in the iteration column so row selection works with a keyboard.
  function setSelection(enabled, index) {
    selectionEnabled = enabled;
    for (const [position, row] of [...element.querySelectorAll("tbody tr")].entries()) {
      row.classList.toggle("iteration-table__row--selectable", enabled);
      row.classList.toggle("iteration-table__row--selected", enabled && position === index);
      const cell = row.querySelector('[data-column="iteration"]');
      if (!cell) continue;
      const label = cell.dataset.iterationLabel;
      if (enabled) {
        let button = cell.querySelector("button");
        if (!button) { button = document.createElement("button"); button.type = "button"; cell.replaceChildren(button); }
        button.textContent = label;
        button.setAttribute("aria-label", `Show iteration ${label} on graph`);
        button.setAttribute("aria-pressed", String(position === index));
      } else cell.textContent = label;
    }
  }
  // Delegate row and native-button clicks to the selected trace position.
  element.addEventListener("click", event => {
    const row = event.target.closest("tbody tr");
    if (selectionEnabled && row && element.contains(row)) onSelect?.(Number(row.dataset.position));
  }, { signal: events.signal });
  // Expose horizontal overflow guidance when the iteration table needs it.
  function updateOverflow() {
    if (scroll.hidden || scroll.clientWidth === 0) { hint.hidden = true; return; }
    if (resetScrollPending) { scroll.scrollLeft = 0; scroll.scrollTop = 0; resetScrollPending = false; }
    hint.hidden = scroll.scrollWidth <= scroll.clientWidth;
  }
  const observer = new ResizeObserver(updateOverflow);
  observer.observe(scroll);
  return {
    element,
    setSelection,
    // Measure the width required to display all iteration columns.
    getPreferredWidth() {
      if (scroll.hidden || scroll.clientWidth === 0) return 0;
      const table = scroll.querySelector("table");
      const originalWidth = table.style.width;
      table.style.width = "max-content";
      const width = table.getBoundingClientRect().width;
      table.style.width = originalWidth;
      const style = getComputedStyle(element);
      return Math.ceil(width + parseFloat(style.paddingLeft) + parseFloat(style.paddingRight));
    },
    // Render the supplied columns and rows without recalculating solver values.
    setData(columns = [], rows = [], message = "", notice = "", emptyTitle = "No iterations yet") {
      empty.hidden = rows.length > 0;
      heading.hidden = scroll.hidden = rows.length === 0;
      const noticeElement = element.querySelector(".iteration-table__notice");
      noticeElement.textContent = notice;
      noticeElement.hidden = !notice;
      empty.querySelector("h3").textContent = emptyTitle;
      empty.querySelector("p").textContent = message || "Run a calculation to follow the method, one step at a time.";
      const head = element.querySelector("thead");
      const body = element.querySelector("tbody");
      head.replaceChildren();
      body.replaceChildren();
      const header = document.createElement("tr");
      for (const column of columns) {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.textContent = column.label;
        cell.dataset.column = column.key;
        if (column.title) { cell.title = column.title; cell.setAttribute("aria-label", `${column.label}: ${column.title}`); }
        header.append(cell);
      }
      head.append(header);
      const fragment = document.createDocumentFragment();
      for (const [position, row] of rows.entries()) {
        const tr = document.createElement("tr");
        tr.dataset.position = String(position);
        // Use the solver's terminal tolerance check; never compare rounded values.
        const withinTolerance = position === rows.length - 1 && row.withinTolerance === true;
        tr.classList.toggle("iteration-table__row--within-tolerance", withinTolerance);
        for (const column of columns) {
          const cell = document.createElement("td");
          const value = row[column.key];
          cell.textContent = formatValue(value);
          cell.dataset.column = column.key;
          if (column.key === "iteration") cell.dataset.iterationLabel = cell.textContent;
          if (typeof value === "boolean") cell.dataset.boolean = String(value);
          if (withinTolerance && column.role === "estimate" && Number.isFinite(value)) {
            cell.classList.add("iteration-table__root");
          }
          tr.append(cell);
        }
        fragment.append(tr);
      }
      body.append(fragment);
      resetScrollPending = rows.length > 0;
      updateOverflow();
    },
    // Release the resources and state owned by this instance.
    destroy() { events.abort(); observer.disconnect(); element.remove(); },
  };
}
