/**
 * The table view, a sortable list of the filtered editions. Sorting is in
 * table_sort.js. This module only draws.
 */
import { countryKey, rankIn } from "./filters.js";
import { countryName, t } from "./i18n.js";
import { isWorkshop, nextSubmission, shortName } from "./model.js";
import { COLUMNS, extensionsOf, sortEditions } from "./table_sort.js";
import { formatLocal, formatRange } from "./timefmt.js";

/** Rows drawn at first, and added per "show more". */
export const PAGE_ROWS = 200;

/**
 * Create the table view.
 *
 * Parameters
 * ----------
 * container
 *     Element to draw into.
 * onOpen
 *     Called with an edition id when a row is chosen.
 *
 * Returns
 * -------
 * An object with ``render(editions, context)``.
 */
export function createTable(container, onOpen) {
  let column = "deadline";
  let direction = "asc";
  let limit = PAGE_ROWS;
  let last = null;

  function render(editions, context) {
    last = { editions, context };
    container.replaceChildren();
    if (!editions.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = t("filter.none_match");
      container.append(empty);
      return;
    }
    const sorted = sortEditions(editions, column, direction, { ...context, countryName });
    const table = document.createElement("table");
    table.className = "cfp-table";
    const head = table.createTHead().insertRow();
    for (const name of COLUMNS) {
      const cell = document.createElement("th");
      cell.scope = "col";
      if (name === column) cell.setAttribute("aria-sort", direction === "asc" ? "ascending" : "descending");
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = t(`table.${name}`);
      button.setAttribute("aria-label", t("table.sort", { name: t(`table.${name}`) }));
      button.addEventListener("click", () => {
        if (column === name) direction = direction === "asc" ? "desc" : "asc";
        else {
          column = name;
          direction = name === "extended" ? "desc" : "asc";
        }
        limit = PAGE_ROWS;
        render(last.editions, last.context);
        container.querySelector(`th[aria-sort] button`)?.focus();
      });
      cell.append(button);
      head.append(cell);
    }
    const body = table.createTBody();
    const now = context.now || new Date();
    for (const edition of sorted.slice(0, limit)) {
      const row = body.insertRow();
      row.dataset.edition = edition.id;
      const acronym = row.insertCell();
      acronym.className = "acr";
      const open = document.createElement("button");
      open.type = "button";
      open.textContent = shortName(edition);
      open.addEventListener("click", (event) => {
        event.stopPropagation();
        onOpen(edition.id, open);
      });
      acronym.append(open);
      row.insertCell().textContent = edition.name || "";
      row.insertCell().textContent = isWorkshop(edition) ? t("kind.workshop") : t("kind.conference");
      const country = countryKey(edition);
      row.insertCell().textContent = [edition.city, countryName(country)].filter(Boolean).join(", ");
      const dates = row.insertCell();
      dates.className = "nowrap";
      dates.textContent = formatRange(edition.start, edition.end) || "";
      const deadline = row.insertCell();
      deadline.className = "nowrap";
      const next = nextSubmission(edition, now);
      deadline.textContent = next ? formatLocal(next.toISOString()) : "";
      if (next && next < now) deadline.classList.add("muted");
      const rank = row.insertCell();
      const value = rankIn(edition, context.rankSource, context.rankings);
      const pill = document.createElement("span");
      pill.className = "rank-pill";
      pill.textContent = value || "–";
      rank.append(pill);
      if (!value) {
        // A label on a plain span is not read, so say it in hidden text.
        pill.setAttribute("aria-hidden", "true");
        const hidden = document.createElement("span");
        hidden.className = "visually-hidden";
        hidden.textContent = t("rank.unknown");
        rank.append(hidden);
      }
      const extended = extensionsOf(edition);
      row.insertCell().textContent = extended ? `↻${extended}` : "";
      row.addEventListener("click", () => onOpen(edition.id, open));
    }
    container.append(table);
    if (sorted.length > limit) {
      const more = document.createElement("div");
      more.className = "table-more";
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn";
      button.textContent = t("table.more", { count: sorted.length - limit });
      button.addEventListener("click", () => {
        const first = limit;
        limit += PAGE_ROWS;
        render(last.editions, last.context);
        // The button is gone after drawing, so move to the first new row.
        container.querySelectorAll("tbody tr")[first]?.querySelector("button")?.focus();
      });
      more.append(button);
      container.append(more);
    }
  }

  return { render };
}
