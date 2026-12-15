/**
 * Dates and times for display. Pure functions, no DOM.
 *
 * Deadlines are stored as ISO 8601 times with the offset the source gave,
 * ``-12:00`` for Anywhere on Earth. They are shown in the viewer's time zone
 * with the original time next to them.
 */

const OFFSET_RE = /(Z|[+-]\d{2}:?\d{2})$/;

/**
 * Offset written at the end of an ISO time.
 *
 * Parameters
 * ----------
 * iso
 *     ISO 8601 time.
 *
 * Returns
 * -------
 * Minutes east of UTC, or ``null`` when the time has no offset.
 */
export function offsetMinutes(iso) {
  const match = OFFSET_RE.exec(String(iso || ""));
  if (!match) return null;
  if (match[1] === "Z") return 0;
  const sign = match[1][0] === "-" ? -1 : 1;
  const digits = match[1].slice(1).replace(":", "");
  return sign * (Number(digits.slice(0, 2)) * 60 + Number(digits.slice(2, 4)));
}

/**
 * Name of an offset, ``AoE`` for minus twelve hours.
 *
 * Parameters
 * ----------
 * minutes
 *     Minutes east of UTC.
 *
 * Returns
 * -------
 * ``AoE``, ``UTC`` or text such as ``UTC+5:30``.
 */
export function offsetName(minutes) {
  if (minutes === -720) return "AoE";
  if (minutes === 0) return "UTC";
  const sign = minutes < 0 ? "−" : "+";
  const hours = Math.floor(Math.abs(minutes) / 60);
  const rest = Math.abs(minutes) % 60;
  return `UTC${sign}${hours}${rest ? `:${String(rest).padStart(2, "0")}` : ""}`;
}

/**
 * Date and time as written by the source, in its own offset.
 *
 * Parameters
 * ----------
 * iso
 *     ISO 8601 time with an offset.
 * locale
 *     Locale for ``Intl.DateTimeFormat``.
 *
 * Returns
 * -------
 * Text such as ``23 Sep 2026, 23:59 AoE``, or ``null`` for a bad time.
 */
export function formatOriginal(iso, locale = "en") {
  const date = new Date(iso);
  const minutes = offsetMinutes(iso);
  if (Number.isNaN(date.getTime()) || minutes === null) return null;
  const shifted = new Date(date.getTime() + minutes * 60000);
  const text = new Intl.DateTimeFormat(locale, {
    day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: "UTC",
  }).format(shifted);
  return `${text} ${offsetName(minutes)}`;
}

/**
 * Date and time in the viewer's time zone.
 *
 * Parameters
 * ----------
 * iso
 *     ISO 8601 time.
 * locale
 *     Locale for ``Intl.DateTimeFormat``.
 * timeZone
 *     IANA time zone, defaults to the browser's.
 *
 * Returns
 * -------
 * Text such as ``24 Sep 2026, 19:59``, or ``null`` for a bad time.
 */
export function formatLocal(iso, locale = "en", timeZone = undefined) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return null;
  return new Intl.DateTimeFormat(locale, {
    day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone,
  }).format(date);
}

/**
 * A ``YYYY-MM-DD`` day for display.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * locale
 *     Locale for ``Intl.DateTimeFormat``.
 *
 * Returns
 * -------
 * Text such as ``16 May 2027``, or ``null`` when there is no day.
 */
export function formatDay(day, locale = "en") {
  if (!day || !/^\d{4}-\d{2}-\d{2}$/.test(day)) return null;
  const [year, month, date] = day.split("-").map(Number);
  return new Intl.DateTimeFormat(locale, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(Date.UTC(year, month - 1, date)));
}

/**
 * A date range for display.
 *
 * Parameters
 * ----------
 * start
 *     First day as ``YYYY-MM-DD``.
 * end
 *     Last day as ``YYYY-MM-DD``.
 * locale
 *     Locale for ``Intl.DateTimeFormat``.
 *
 * Returns
 * -------
 * Text such as ``16 – 21 May 2027``, or ``null`` when there is no start.
 */
export function formatRange(start, end, locale = "en") {
  if (!start) return null;
  if (!end || end === start) return formatDay(start, locale);
  const toDate = (day) => {
    const [year, month, date] = day.split("-").map(Number);
    return new Date(Date.UTC(year, month - 1, date));
  };
  const format = new Intl.DateTimeFormat(locale, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  return format.formatRange ? format.formatRange(toDate(start), toDate(end)) : `${formatDay(start, locale)} – ${formatDay(end, locale)}`;
}

/**
 * Time left before a deadline, when it is close.
 *
 * Parameters
 * ----------
 * iso
 *     Deadline as an ISO 8601 time.
 * now
 *     The current moment.
 * withinDays
 *     Only deadlines closer than this are counted.
 *
 * Returns
 * -------
 * An object with ``days``, ``hours`` and ``minutes``, or ``null`` when the
 * deadline has passed or is further away.
 */
export function countdown(iso, now, withinDays = 14) {
  const left = new Date(iso).getTime() - now.getTime();
  if (Number.isNaN(left) || left <= 0 || left >= withinDays * 86400000) return null;
  const minutesLeft = Math.floor(left / 60000);
  return {
    days: Math.floor(minutesLeft / 1440),
    hours: Math.floor((minutesLeft % 1440) / 60),
    minutes: minutesLeft % 60,
  };
}
