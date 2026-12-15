/**
 * Links that open the "new event" form of Google Calendar and Outlook.
 * The URL templates live in ``calendar_links.json``.
 */

import templates from "./calendar_links.json";

function compact(iso) {
  return iso.replace(/[-:]/g, "").replace(/\.\d{3}/, "");
}

/**
 * Fill one template with the values of a calendar item.
 *
 * Parameters
 * ----------
 * template
 *     Object with ``base`` and ``params``, where values hold ``{name}``
 *     placeholders.
 * values
 *     Object from placeholder name to text.
 *
 * Returns
 * -------
 * The URL. Parameters whose value ends up empty are left out.
 */
export function fillTemplate(template, values) {
  const query = [];
  for (const [key, pattern] of Object.entries(template.params)) {
    const value = pattern.replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
    if (value === "") continue;
    query.push(`${encodeURIComponent(key)}=${encodeURIComponent(value)}`);
  }
  return `${template.base}?${query.join("&")}`;
}

/**
 * Google Calendar link for one item.
 *
 * Parameters
 * ----------
 * item
 *     Item from ``calendarItems``.
 * config
 *     Templates, defaults to ``calendar_links.json``.
 *
 * Returns
 * -------
 * The URL. Timed items use UTC ``YYYYMMDDTHHMMSSZ``. All day items use
 * ``YYYYMMDD`` with the end day not included.
 */
export function googleLink(item, config = templates) {
  const dates = item.allDay
    ? `${item.start.replace(/-/g, "")}/${item.end.replace(/-/g, "")}`
    : `${compact(item.start)}/${compact(item.end)}`;
  return fillTemplate(config.google, { title: item.title, dates, details: item.details, location: item.location });
}

/**
 * Outlook link for one item.
 *
 * Parameters
 * ----------
 * item
 *     Item from ``calendarItems``.
 * account
 *     ``personal`` for outlook.live.com or ``work`` for outlook.office.com.
 * config
 *     Templates, defaults to ``calendar_links.json``.
 *
 * Returns
 * -------
 * The URL. All day items use ``YYYY-MM-DD`` and ``allday=true``.
 */
export function outlookLink(item, account = "personal", config = templates) {
  const template = account === "work" ? config.outlook_work : config.outlook_personal;
  const values = item.allDay
    ? { start: item.start, end: item.end, allday: "true" }
    : { start: item.start.replace(/\.\d{3}Z$/, "Z"), end: item.end.replace(/\.\d{3}Z$/, "Z"), allday: "" };
  return fillTemplate(template, { ...values, title: item.title, details: item.details, location: item.location });
}
