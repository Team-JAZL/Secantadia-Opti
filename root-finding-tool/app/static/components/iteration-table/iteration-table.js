import { icon } from "../../js/icons.js";

export function createIterationTable() {
  const element = document.createElement("section");
  element.className = "iteration-table";
  element.innerHTML = `<p class="iteration-table__notice" hidden></p><div class="iteration-table__empty">${icon("table")}<h3>No iterations yet</h3><p>Run a calculation to follow the method, one step at a time.</p></div><div class="iteration-table__scroll" tabindex="0" role="region" aria-label="Iteration data" hidden><table><caption>Calculation iterations</caption><thead></thead><tbody></tbody></table></div>`;
  const empty = element.querySelector(".iteration-table__empty");
  const scroll = element.querySelector(".iteration-table__scroll");
  return {
    element,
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
        header.append(cell);
      }
      head.append(header);
      for (const row of rows) {
        const tr = document.createElement("tr");
        for (const column of columns) {
          const cell = document.createElement("td");
          cell.textContent = row[column.key] == null ? "—" : String(row[column.key]);
          tr.append(cell);
        }
        body.append(tr);
      }
    },
    destroy() { element.remove(); },
  };
}
