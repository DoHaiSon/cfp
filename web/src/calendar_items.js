/**
 * Calendar items (one per milestone or for the event days) shared by the
 * Google, Outlook and .ics exports. Pure functions, no DOM, no JSON imports,
 * so the build script can use them in Node as well.
 */

import { formatOriginal } from "./timefmt.js";
import { nextDay } from "./events.js";
import { milestoneType, milestonesOf, shortName, valueOf, venuesOf } from "./model.js";

export const DEADLINE_MINUTES = 30;

/**
 * One place as ``City, Country``.
 *
 * Parameters
 * ----------
 * city
 *     City name, or nothing.
 * country
 *     Country code, ``ONLINE`` or nothing.
 * countryName
 *     Function from a country code to its name.
 *
 * Returns
 * -------
 * The text, empty when both are missing.
 */
export function cityCountry(city, country, countryName = (code) => code) {
  const parts = [];
  if (city) parts.push(city);
  if (country === "ONLINE") parts.push("Online");
  else if (country) parts.push(countryName(country));
  return parts.join(", ");
}

/**
 * Place of an edition as one line.
 *
 * An edition held in more than one place shows its main venue and the
 * number of the others, as in ``Sydney, Australia +2``, or with ``all``
 * every venue, joined by `` · ``.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary or detail.
 * countryName
 *     Function from a country code to its name.
 * all
 *     True to name every venue.
 *
 * Returns
 * -------
 * Text such as ``Toronto, Canada``, or an empty string.
 */
export function placeText(edition, countryName = (code) => code, all = false) {
  const venues = venuesOf(edition);
  if (venues.length) {
    const names = venues.map((venue) => cityCountry(venue.city, venue.country, countryName));
    return all ? names.join(" · ") : `${names[0]} +${venues.length - 1}`;
  }
  return cityCountry(edition.city, valueOf(edition.country), countryName);
}

/**
 * Calendar items for chosen milestones of one edition.
 *
 * A deadline becomes an event of ``DEADLINE_MINUTES`` that ends at the
 * deadline. The event days become one all day event from start to end, with
 * the end day not included, as calendars expect.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary or detail.
 * milestones
 *     Milestones to export, each with ``type``, ``track`` and ``at``.
 *     ``{type: "conference"}`` stands for the event days.
 * options
 *     Object with ``labels`` (type to name), ``siteUrl`` (address of the
 *     site, for the link back), ``countryName`` and ``locale``.
 *
 * Returns
 * -------
 * A list of items with ``uid``, ``title``, ``allDay``, ``start``, ``end``,
 * ``details``, ``location`` and ``url``. Milestones without a time are left
 * out.
 */
export function calendarItems(edition, milestones, options = {}) {
  const labels = options.labels || {};
  const siteUrl = options.siteUrl || "";
  const link = siteUrl ? `${siteUrl.replace(/#.*$/, "")}#edition=${encodeURIComponent(edition.id)}` : "";
  const location = placeText(edition, options.countryName, true);
  const items = [];
  for (const milestone of milestones) {
    const type = milestone.type === "conference" ? "conference" : milestoneType(milestone.type);
    const track = milestone.track || "main";
    const lines = [];
    if (edition.name) lines.push(edition.name);
    if (edition.homepage) lines.push(edition.homepage);
    let item;
    if (type === "conference") {
      if (!edition.start) continue;
      const last = edition.end && edition.end >= edition.start ? edition.end : edition.start;
      item = { allDay: true, start: edition.start, end: nextDay(last) };
    } else {
      if (!milestone.at || milestone.status === "tbd") continue;
      const end = new Date(milestone.at);
      if (Number.isNaN(end.getTime())) continue;
      const original = formatOriginal(milestone.at, options.locale || "en");
      if (original) lines.push(`${labels.deadline || "Deadline"}: ${original}`);
      item = { allDay: false, start: new Date(end.getTime() - DEADLINE_MINUTES * 60000).toISOString(), end: end.toISOString() };
    }
    if (link) lines.push(link);
    const label = labels[type] || type;
    items.push({
      ...item,
      uid: `${edition.id}-${track}-${type}@cfp-tracker`,
      title: `${shortName(edition)} · ${label}${track !== "main" ? ` (${track})` : ""}`,
      details: lines.join("\n"),
      location,
      url: link || edition.homepage || "",
    });
  }
  return items;
}

/**
 * Milestones of an edition to put in an export of the filtered results.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * types
 *     Milestone types shown on the calendar, empty for the default of
 *     submission deadlines and event days.
 *
 * Returns
 * -------
 * A list for ``calendarItems``. Types the contract does not list count as
 * ``other``, as on the calendar. The event days are added once, as
 * ``{type: "conference"}``.
 */
export function exportMilestones(edition, types) {
  const wanted = types && types.length ? types : ["submission", "conference"];
  const chosen = milestonesOf(edition).filter((milestone) => {
    const type = milestoneType(milestone.type);
    return type !== "conference" && wanted.includes(type);
  });
  if (wanted.includes("conference")) chosen.push({ type: "conference" });
  return chosen;
}
