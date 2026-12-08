import { icon } from "../../js/icons.js";

export function createIterationTable() {
  const element = document.createElement("section");
  element.className = "iteration-table";
  element.innerHTML = `<p class="iteration-table__notice" hidden></p><div class="iteration-table__empty">${icon("table")}<h3>No iterations yet</h3><p>Run a calculation to follow the method, one step at a time.</p></div><div class="iteration-table__scroll" tabindex="0" role="region" aria-label="Iteration data" hidden><table><caption>Calculation iterations</caption><thead></thead><tbody></tbody></table></div><p class="iteration-table__scroll-hint" hidden>Scroll horizontally to view all columns.</p>`;
  const empty = element.querySelector(".iteration-table__empty");
  const scroll = element.querySelector(".iteration-table__scroll");
  const hint = element.querySelector(".iteration-table__scroll-hint");
  let resetScrollPending = false;
  const decimal = new Intl.NumberFormat("en", { useGrouping: false, maximumFractionDigits: 9 });
  const scientific = new Intl.NumberFormat("en", { useGrouping: false, notation: "scientific", maximumFractionDigits: 6 });
  function formatValue(value) {
    if (value == null) return "—";
    if (typeof value === "boolean") return value ? "TRUE" : "FALSE";
    if (typeof value === "number" && Number.isFinite(value)) {
      const magnitude = Math.abs(value);
      return (magnitude !== 0 && (magnitude < 1e-6 || magnitude >= 1e9) ? scientific : decimal).format(value);
    }
    return String(value);
  }
  function updateOverflow() {
    if (scroll.hidden || scroll.clientWidth === 0) { hint.hidden = true; return; }
    // Results often arrive while this panel is hidden. Reset only once it has a
    // layout box, so a new method does not reopen at the previous table's end.
    if (resetScrollPending) { scroll.scrollLeft = 0; scroll.scrollTop = 0; resetScrollPending = false; }
    hint.hidden = scroll.scrollWidth <= scroll.clientWidth;
  }
  const observer = new ResizeObserver(updateOverflow);
  observer.observe(scroll);
  return {
    element,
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
    setData(columns = [], rows = [], message = "", notice = "") {
      empty.hidden = rows.length > 0;
      scroll.hidden = rows.length === 0;
      const noticeElement = element.querySelector(".iteration-table__notice");
      noticeElement.textContent = rows.length ? notice : "";
      noticeElement.hidden = !rows.length || !notice;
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
      for (const row of rows) {
        const tr = document.createElement("tr");
        for (const column of columns) {
          const cell = document.createElement("td");
          const value = row[column.key];
          cell.textContent = formatValue(value);
          cell.dataset.column = column.key;
          if (typeof value === "boolean") cell.dataset.boolean = String(value);
          tr.append(cell);
        }
        body.append(tr);
      }
      resetScrollPending = rows.length > 0;
      updateOverflow();
    },
    destroy() { observer.disconnect(); element.remove(); },
  };
}
