/**
 * The list of one day's dates that opens from a day of the year view: a
 * small glass popover beside the day on wide screens and a bottom sheet on
 * phones. This module touches the DOM.
 */
import { createAgenda } from "./agenda.js";
import { t } from "./i18n.js";
import { isPhone } from "./screen.js";

/**
 * Create the day list.
 *
 * Parameters
 * ----------
 * popover
 *     Element that holds the list.
 * onOpen
 *     Called with an edition id and the day cell that opened the list, when
 *     a row is chosen. The list closes first.
 *
 * Returns
 * -------
 * An object with ``open(day, events, anchor)``, ``close(returnFocus)`` and
 * ``isOpen()``.
 */
export function createDayList(popover, onOpen) {
  let anchor = null;
  const head = document.createElement("div");
  head.className = "pop-head";
  const title = document.createElement("h2");
  title.className = "pop-title";
  title.id = "day-list-title";
  const done = document.createElement("button");
  done.type = "button";
  done.className = "btn icon plain pop-close";
  done.setAttribute("aria-label", t("day.close"));
  done.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>';
  done.addEventListener("click", () => close());
  head.append(title, done);
  const body = document.createElement("div");
  body.className = "day-body";
  popover.replaceChildren(head, body);
  popover.setAttribute("role", "dialog");
  popover.setAttribute("aria-labelledby", title.id);
  const scrim = document.createElement("div");
  scrim.className = "pop-scrim";
  scrim.hidden = true;
  popover.before(scrim);
  scrim.addEventListener("click", () => close());

  const agenda = createAgenda(body, (id) => {
    const from = anchor;
    close(false);
    onOpen(id, from);
  }, { title });

  function place() {
    if (popover.hidden || !anchor) return;
    const sheet = isPhone(window.innerWidth);
    popover.classList.toggle("sheet", sheet);
    scrim.hidden = !sheet;
    if (sheet) {
      popover.style.left = "";
      popover.style.top = "";
      return;
    }
    const box = anchor.getBoundingClientRect();
    const width = popover.offsetWidth;
    const height = popover.offsetHeight;
    let left = box.right + 8;
    if (left + width > window.innerWidth - 8) left = box.left - width - 8;
    left = Math.max(8, Math.min(left, window.innerWidth - width - 8));
    const top = Math.max(8, Math.min(box.top - 12, window.innerHeight - height - 8));
    popover.style.left = `${Math.round(left)}px`;
    popover.style.top = `${Math.round(top)}px`;
  }

  function open(day, events, from) {
    anchor = from;
    agenda.render(day, events);
    popover.hidden = false;
    place();
    const first = body.querySelector(".agenda-row");
    (first || done).focus();
  }

  function close(returnFocus = true) {
    if (popover.hidden) return;
    popover.hidden = true;
    scrim.hidden = true;
    if (returnFocus && anchor && document.contains(anchor)) anchor.focus();
    anchor = null;
  }

  popover.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      close();
    }
  });
  document.addEventListener("pointerdown", (event) => {
    if (popover.hidden || popover.contains(event.target) || event.target === scrim) return;
    // A click on another day opens that day in its place.
    if (anchor && anchor.contains(event.target)) return;
    close(false);
  });
  window.addEventListener("resize", place);

  return { open, close, isOpen: () => !popover.hidden };
}
