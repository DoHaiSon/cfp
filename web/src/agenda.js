/**
 * The list of the events of one day: the agenda under the phone month grid,
 * and the list that opens from a day of the year view. Which events belong
 * to a day is worked out in month_math.js.
 */
import { lang, t } from "./i18n.js";
import { formatDayWith } from "./month_grid.js";

/**
 * Time of a milestone in the viewer's time zone, such as "11:59 AM".
 *
 * Parameters
 * ----------
 * iso
 *     ISO 8601 time, or empty for an all day event.
 *
 * Returns
 * -------
 * The time, or the all day text.
 */
function timeText(iso) {
  const date = iso ? new Date(iso) : null;
  if (!date || Number.isNaN(date.getTime())) return t("agenda.all_day");
  return new Intl.DateTimeFormat(lang(), { hour: "numeric", minute: "2-digit" }).format(date);
}

/**
 * Notes about an event, such as workshop or extended.
 *
 * Parameters
 * ----------
 * props
 *     The event's ``extendedProps``.
 *
 * Returns
 * -------
 * A list of short texts.
 */
function notesOf(props) {
  const notes = [];
  if (props.workshop) notes.push(t("event.workshop"));
  if (props.extended > 0) notes.push(t("event.extended", { count: props.extended }));
  if (props.status === "tentative" || props.status === "predicted") notes.push(t("event.uncertain"));
  return notes;
}

/**
 * Create the day agenda.
 *
 * Parameters
 * ----------
 * container
 *     Element to draw into.
 * onOpen
 *     Called with an edition id and the row that was chosen.
 * options
 *     Object with ``titleId``, the id of the day title, ``agenda-title`` by
 *     default, and ``title``, an element that already names the list, in
 *     place of the title drawn here.
 *
 * Returns
 * -------
 * An object with ``render(day, events)``.
 */
export function createAgenda(container, onOpen, options = {}) {
  const title = options.title || document.createElement("h2");
  if (!options.title) {
    title.className = "agenda-title";
    title.id = options.titleId || "agenda-title";
  }
  const list = document.createElement("ul");
  list.className = "agenda-list";
  list.setAttribute("aria-labelledby", title.id);
  const empty = document.createElement("p");
  empty.className = "agenda-empty";
  empty.textContent = t("agenda.empty");
  if (options.title) container.replaceChildren(list, empty);
  else container.replaceChildren(title, list, empty);

  /** What the list shows, to leave it as it is when that stays the same. */
  let drawn = null;

  function render(day, events) {
    // Data that lands just after a page slides mostly brings the same
    // events for the day: the list then stays as it is.
    const shows = [lang(), day, ...events.map((event) => {
      const props = event.extendedProps || {};
      return [event.title, props.type, props.status, props.at, props.editionId, notesOf(props).join(" · ")].join("~");
    })].join("|");
    if (shows === drawn) return;
    drawn = shows;
    title.textContent = day ? formatDayWith(day, { weekday: "long", month: "long", day: "numeric" }) : "";
    list.replaceChildren();
    empty.hidden = events.length > 0;
    for (const event of events) {
      const props = event.extendedProps || {};
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.className = `agenda-row ev-${props.type || "other"}`;
      if (props.status === "tentative" || props.status === "predicted") button.classList.add("ev-uncertain");
      button.dataset.edition = props.editionId;
      const time = document.createElement("span");
      time.className = "agenda-time";
      time.textContent = props.type === "conference" ? t("agenda.all_day") : timeText(props.at);
      const bar = document.createElement("span");
      bar.className = "agenda-bar";
      bar.setAttribute("aria-hidden", "true");
      const text = document.createElement("span");
      text.className = "agenda-text";
      const name = document.createElement("span");
      name.className = "agenda-name";
      name.textContent = event.title;
      text.append(name);
      const notes = notesOf(props);
      if (notes.length) {
        const meta = document.createElement("span");
        meta.className = "agenda-meta";
        meta.textContent = notes.join(" · ");
        text.append(meta);
      }
      const chevron = document.createElement("span");
      chevron.className = "agenda-chev";
      chevron.setAttribute("aria-hidden", "true");
      chevron.innerHTML = '<svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" /></svg>';
      button.append(time, bar, text, chevron);
      button.addEventListener("click", () => onOpen(props.editionId, button));
      item.append(button);
      list.append(item);
    }
  }

  return { render };
}
