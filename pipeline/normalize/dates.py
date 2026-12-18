"""Parse the many date and deadline formats that CFP sources use.

Deadlines are stored as ISO 8601 strings with an offset. Anywhere on Earth
(AoE) is stored as ``-12:00``. When a source gives only a date, the deadline
is stored as 23:59 AoE and marked ``time_assumed`` so the website can say the
time was not given, rather than presenting a guess as a fact.
"""

import re
from datetime import date, datetime, timedelta, timezone

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

# Fixed offsets for zone names that CFPs use. Seasonal names map to the offset
# their name says (PDT is -7 even in winter), which is what the CFP author meant.
ZONE_OFFSETS = {
    "AOE": -12 * 60, "ANYWHERE ON EARTH": -12 * 60, "UTC-12": -12 * 60,
    "UTC": 0, "GMT": 0, "Z": 0, "WET": 0,
    "BST": 60, "CET": 60, "WEST": 60, "CEST": 120, "EET": 120, "EEST": 180,
    "MSK": 180, "IST": 330, "ICT": 420, "WIB": 420, "SGT": 480, "AWST": 480,
    "CST CHINA": 480, "HKT": 480, "KST": 540, "JST": 540, "ACST": 570,
    "AEST": 600, "AEDT": 660, "NZST": 720, "NZDT": 780,
    "EST": -300, "EDT": -240, "CST": -360, "CDT": -300, "MST": -420,
    "MDT": -360, "PST": -480, "PDT": -420, "AKST": -540, "HST": -600,
    "BRT": -180, "ART": -180,
}

ISO_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})\s*$")
OFFSET_RE = re.compile(r"(?:UTC|GMT)\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?", re.I)
TIME_RE = re.compile(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(am|pm)?", re.I)


# Vietnamese dates: "ngày 7 tháng 11 năm 2026", "7 - 8 tháng 11 năm 2026".
VIETNAMESE_RE = re.compile(r"(?:ngày\s+)?(\d{1,2}(?:\s*[-–—]\s*\d{1,2})?)\s+tháng\s+(\d{1,2})\s*(?:,|năm)\s*(\d{4})",
                           re.I)
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")


def _english(text):
    """``text`` with Vietnamese dates written in English ("7 - 8 November 2026")."""
    def swap(match):
        month = int(match.group(2))
        if not 1 <= month <= 12:
            return match.group(0)
        return f"{match.group(1)} {MONTH_NAMES[month - 1]} {match.group(3)}"
    return VIETNAMESE_RE.sub(swap, text)


def parse_date(value):
    """Parse a calendar date written in a common CFP format.

    Parameters
    ----------
    value
        A string such as ``2026-09-23``, ``Sep 23, 2026``, ``23 September
        2026`` or ``23/09/2026``, or a :class:`datetime.date`.

    Returns
    -------
    A :class:`datetime.date`, or ``None`` when the value cannot be read.
    Day-first is assumed for ``dd/mm/yyyy``, which is the form CFP sources
    outside the US use. ``mm/dd/yyyy`` is only accepted when the first number
    cannot be a day-of-month order mistake (it is above 12).
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = _english(str(value).strip())
    if not text or text.lower() in {"tbd", "tba", "n/a", "none", "unknown"}:
        return None
    match = ISO_DATE_RE.match(text)
    if match:
        return _safe_date(*map(int, match.groups()))
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    cleaned = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text, flags=re.I)
    cleaned = re.sub(r"[,.]", " ", cleaned)
    words = cleaned.split()
    lowered = [word.lower() for word in words]
    numbers = [int(word) for word in words if word.isdigit()]
    month = next((MONTHS[word] for word in lowered if word in MONTHS), None)
    if month:
        year = next((n for n in numbers if n > 1900), None)
        day = next((n for n in numbers if 1 <= n <= 31), None)
        if year and day:
            return _safe_date(year, month, day)
        return None
    match = re.match(r"^\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", text)
    if match:
        first, second, year = map(int, match.groups())
        if first > 12:
            return _safe_date(year, second, first)
        if second > 12:
            return _safe_date(year, first, second)
        return _safe_date(year, second, first)
    return None


def _safe_date(year, month, day):
    """Build a date, returning ``None`` for impossible values.

    Parameters
    ----------
    year
        Four-digit year.
    month
        Month number.
    day
        Day of month.

    Returns
    -------
    The date or ``None``.
    """
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_offset(text):
    """Read a time zone written as a name or as a UTC offset.

    Parameters
    ----------
    text
        Text that may contain ``AoE``, ``UTC+8``, ``GMT-05:00``, ``PST`` and
        similar.

    Returns
    -------
    The offset in minutes east of UTC, or ``None`` when no zone is present.
    """
    if not text:
        return None
    match = OFFSET_RE.search(text)
    if match:
        sign = -1 if match.group(1) == "-" else 1
        hours = int(match.group(2))
        minutes = int(match.group(3) or 0)
        return sign * (hours * 60 + minutes)
    upper = text.upper()
    if "ANYWHERE ON EARTH" in upper:
        return ZONE_OFFSETS["AOE"]
    for name, offset in sorted(ZONE_OFFSETS.items(), key=lambda item: -len(item[0])):
        if name == "Z":
            continue
        if re.search(r"(?<![A-Z])" + re.escape(name) + r"(?![A-Z])", upper):
            return offset
    return None


def format_offset(minutes):
    """Format an offset in minutes as ``+HH:MM``.

    Parameters
    ----------
    minutes
        Offset east of UTC.

    Returns
    -------
    The offset string.
    """
    sign = "-" if minutes < 0 else "+"
    minutes = abs(minutes)
    return f"{sign}{minutes // 60:02d}:{minutes % 60:02d}"


def parse_deadline(value, zone=None):
    """Parse a deadline into an ISO 8601 string with an offset.

    Parameters
    ----------
    value
        Deadline text, for example ``2026-09-23T23:59:00-12:00``,
        ``Sep 23, 2026 23:59 AoE`` or ``2026-09-23``.
    zone
        Optional zone text from a separate field, used when ``value`` has none.

    Returns
    -------
    A dict with ``at`` (ISO string), ``time_assumed`` and ``zone_assumed``,
    or ``None`` when no date can be read. A date without a time becomes 23:59
    with ``time_assumed`` set. A time without a zone becomes AoE with
    ``zone_assumed`` set.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone(timedelta(hours=-12)))
            return {"at": value.isoformat(), "time_assumed": False, "zone_assumed": True}
        return {"at": value.isoformat(), "time_assumed": False, "zone_assumed": False}
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if "T" in text or " " in text.strip():
            if parsed.tzinfo is not None:
                return {"at": parsed.isoformat(), "time_assumed": False, "zone_assumed": False}
            offset = parse_offset(zone)
            zone_assumed = offset is None
            offset = ZONE_OFFSETS["AOE"] if offset is None else offset
            parsed = parsed.replace(tzinfo=timezone(timedelta(minutes=offset)))
            return {"at": parsed.isoformat(), "time_assumed": False, "zone_assumed": zone_assumed}
    except ValueError:
        pass
    day = parse_date(TIME_RE.sub(" ", OFFSET_RE.sub(" ", text)) if TIME_RE.search(text) else text)
    if day is None:
        leading = re.match(r"^\s*(\d{4}-\d{1,2}-\d{1,2})", text)
        day = parse_date(leading.group(1) if leading else text.split("T")[0])
    if day is None:
        return None
    time_match = TIME_RE.search(re.sub(r"^\s*\d{4}-\d{1,2}-\d{1,2}", "", text))
    offset = parse_offset(text)
    if offset is None:
        offset = parse_offset(zone)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2))
        meridiem = (time_match.group(4) or "").lower()
        if meridiem == "pm" and hour < 12:
            hour += 12
        if meridiem == "am" and hour == 12:
            hour = 0
        time_assumed = False
    else:
        hour, minute = 23, 59
        time_assumed = True
    zone_assumed = offset is None
    if offset is None:
        offset = ZONE_OFFSETS["AOE"]
    moment = datetime(day.year, day.month, day.day, min(hour, 23), min(minute, 59),
                      tzinfo=timezone(timedelta(minutes=offset)))
    return {"at": moment.isoformat(), "time_assumed": time_assumed, "zone_assumed": zone_assumed and not time_assumed}


def parse_range(text):
    """Parse a date range such as ``May 16-21, 2027`` or ``16 - 21 May 2027``.

    Parameters
    ----------
    text
        Range text. A single date is returned as a one-day range.

    Returns
    -------
    A tuple ``(start, end)`` of dates, either of which may be ``None``.
    """
    if not text:
        return None, None
    text = _english(str(text).strip())
    whole = parse_date(text) if ISO_DATE_RE.match(text) else None
    if whole:
        return whole, whole
    iso_pair = re.match(r"^\s*(\d{4}-\d{1,2}-\d{1,2})\s*(?:to|until|–|—|-|/)\s*(\d{4}-\d{1,2}-\d{1,2})\s*$", text)
    if iso_pair:
        return parse_date(iso_pair.group(1)), parse_date(iso_pair.group(2))
    parts = re.split(r"\s+(?:to|until|–|—|-)\s+|\s*[–—]\s*|(?<=\d)\s*-\s*(?=\w)", text, maxsplit=1)
    if len(parts) == 1:
        single = parse_date(text)
        return single, single
    left, right = parts[0].strip(), parts[1].strip()
    end = parse_date(right)
    start = parse_date(left)
    if end is None:
        right_words = re.sub(r"[,.]", " ", right).split()
        right_numbers = [int(w) for w in right_words if w.isdigit()]
        right_year = next((n for n in right_numbers if n > 1900), None)
        right_day = next((n for n in right_numbers if 1 <= n <= 31), None)
        # The end day belongs to the month written just before it, so
        # "May 31 and June 2-4, 2026" ends in June, not May.
        left_months = [MONTHS[w.lower()] for w in re.sub(r"[,.]", " ", left).split() if w.lower() in MONTHS]
        if right_year and right_day and left_months:
            end = _safe_date(right_year, left_months[-1], right_day)
    if end and start is None:
        left_words = re.sub(r"[,.]", " ", left).split()
        left_months = [MONTHS[w.lower()] for w in left_words if w.lower() in MONTHS]
        left_month = left_months[0] if left_months else None
        left_day = next((int(w) for w in left_words if w.isdigit() and int(w) <= 31), None)
        right_words = re.sub(r"[,.]", " ", right).split()
        right_month = next((MONTHS[w.lower()] for w in right_words if w.lower() in MONTHS), None)
        if left_day and left_month:
            start = _safe_date(end.year, left_month, left_day)
        elif left_day:
            start = _safe_date(end.year, end.month, left_day)
        if end and right_month is None and left_months:
            end = _safe_date(end.year, left_months[-1], end.day)
        if start and end and start > end:
            start = _safe_date(end.year - 1, start.month, start.day)
    if start is None and end is None:
        return None, None
    return start, end


def to_date(iso_text):
    """Calendar date part of an ISO string, in its own offset.

    Parameters
    ----------
    iso_text
        ISO 8601 date or date-time.

    Returns
    -------
    A :class:`datetime.date` or ``None``.
    """
    if not iso_text:
        return None
    try:
        return datetime.fromisoformat(str(iso_text).replace("Z", "+00:00")).date()
    except ValueError:
        return parse_date(iso_text)


def to_utc(iso_text):
    """Aware UTC datetime for an ISO string.

    Parameters
    ----------
    iso_text
        ISO 8601 date-time with an offset. A bare date is read as 23:59 AoE.

    Returns
    -------
    A timezone-aware :class:`datetime.datetime`, or ``None``.
    """
    if not iso_text:
        return None
    try:
        moment = datetime.fromisoformat(str(iso_text).replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        if len(str(iso_text)) <= 10:
            moment = moment.replace(hour=23, minute=59)
        moment = moment.replace(tzinfo=timezone(timedelta(hours=-12)))
    return moment.astimezone(timezone.utc)
