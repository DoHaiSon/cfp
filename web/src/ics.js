/**
 * iCalendar (RFC 5545) files. Pure functions, no DOM, usable in Node.
 */

/**
 * Escape text for an iCalendar property value.
 *
 * Parameters
 * ----------
 * text
 *     Any text.
 *
 * Returns
 * -------
 * The text with backslash, semicolon, comma and new lines escaped.
 */
export function escapeText(text) {
  return String(text ?? "")
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r?\n/g, "\\n");
}

/**
 * Fold a content line at 75 octets, as RFC 5545 asks.
 *
 * Parameters
 * ----------
 * line
 *     One unfolded line.
 *
 * Returns
 * -------
 * The line, split with CRLF and a space where needed. UTF-8 characters are
 * never cut in half.
 */
export function foldLine(line) {
  const encoder = new TextEncoder();
  const parts = [];
  let current = "";
  let size = 0;
  for (const char of line) {
    const charSize = encoder.encode(char).length;
    const limit = parts.length === 0 ? 75 : 74;
    if (size + charSize > limit) {
      parts.push(current);
      current = "";
      size = 0;
    }
    current += char;
    size += charSize;
  }
  parts.push(current);
  return parts.join("\r\n ");
}

function utcStamp(iso) {
  return new Date(iso).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
}

function dayStamp(day) {
  return day.replace(/-/g, "");
}

/**
 * Build an .ics file from calendar items.
 *
 * Parameters
 * ----------
 * items
 *     Items from ``calendarItems``.
 * options
 *     Object with ``name`` (calendar name), ``stamp`` (ISO time written as
 *     ``DTSTAMP``, defaults to now) and ``refreshHours`` (advice to
 *     subscribers on how often to reload).
 *
 * Returns
 * -------
 * The file text with CRLF line ends. Each event keeps the stable ``UID`` of
 * its item, so importing a newer file updates events instead of adding them.
 */
export function buildIcs(items, options = {}) {
  const stamp = utcStamp(options.stamp || new Date().toISOString());
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Calls For Papers Tracker//EN",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
  ];
  if (options.name) lines.push(`X-WR-CALNAME:${escapeText(options.name)}`);
  if (options.refreshHours) {
    lines.push(`REFRESH-INTERVAL;VALUE=DURATION:PT${options.refreshHours}H`);
    lines.push(`X-PUBLISHED-TTL:PT${options.refreshHours}H`);
  }
  for (const item of items) {
    lines.push("BEGIN:VEVENT");
    lines.push(`UID:${escapeText(item.uid)}`);
    lines.push(`DTSTAMP:${stamp}`);
    if (item.allDay) {
      lines.push(`DTSTART;VALUE=DATE:${dayStamp(item.start)}`);
      lines.push(`DTEND;VALUE=DATE:${dayStamp(item.end)}`);
    } else {
      lines.push(`DTSTART:${utcStamp(item.start)}`);
      lines.push(`DTEND:${utcStamp(item.end)}`);
    }
    lines.push(`SUMMARY:${escapeText(item.title)}`);
    if (item.details) lines.push(`DESCRIPTION:${escapeText(item.details)}`);
    if (item.location) lines.push(`LOCATION:${escapeText(item.location)}`);
    if (item.url) lines.push(`URL:${item.url}`);
    lines.push("END:VEVENT");
  }
  lines.push("END:VCALENDAR");
  return lines.map(foldLine).join("\r\n") + "\r\n";
}
