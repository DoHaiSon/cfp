"""Choose the event dates of an edition from the dates its sources give.

Sources disagree, and some of them are plainly wrong: an aggregator keeps the
previous year's dates under the new edition, a listing gives an end before
its start, or a venue's "start date" is the day its submission site opened.
The normalizer must pick correct dates every year without hand fixes, so it
checks every reading against the edition year before using it.

Rules, in order:

1. Each record of the cluster offers one or more readings (its date fields,
   then its free-text range), see ``date_options`` in ``extract.py``. A
   reading is ``lone`` when the source gave one date and no end.
2. A reading is plausible when its end is not before its start, the event
   lasts at most :data:`MAX_EVENT_DAYS` days, and it starts in the edition
   year. A start in December of the year before or January of the year after
   ("edge of year") is accepted too when the reading is a full range: some
   events named for the next year start late in December, and a few editions
   slip into the next January (ICPR 2020 met in January 2021). A lone date at
   the edge of the year is not accepted, because OpenReview's venue "start
   date" is often the day the submission site opened, months before the
   event.
3. Plausible readings are ranked: inside the year before edge of year, then
   full ranges before lone dates (a lone date gives no end, so a one-day
   event would replace a week-long one), then the record order of
   :func:`build.pick` (official sources first, then the newest snapshot), and
   within a record its date fields before its text.
4. When no reading is plausible, the edition gets no dates and the flag
   ``event_dates_dropped``. A reviewer's ``start``/``end`` override always wins.
"""

from datetime import date, timedelta

# Longest event accepted, in days from start to end. Conferences and their
# workshops last at most two weeks, summer schools up to about four. A longer
# span is a deadline range or a typing error in the source (WikiCFP lists
# "Jan 7, 2023 - Mar 7, 2023" for a 2022 conference).
MAX_EVENT_DAYS = 31

IN_YEAR = "in_year"
EDGE_OF_YEAR = "edge_of_year"


def _day(value):
    """A :class:`datetime.date` from an ISO date string or a date."""
    if value is None or isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def check(start, end, year, lone=False):
    """Judge one reading of an edition's event dates.

    Parameters
    ----------
    start, end
        ISO dates or :class:`datetime.date`. A missing end counts as a
        one-day event.
    year
        Edition year.
    lone
        True when the source gave a single date with no end. Such a reading
        must start inside the edition year.

    Returns
    -------
    A tuple ``(fit, reason)``. ``fit`` is :data:`IN_YEAR`,
    :data:`EDGE_OF_YEAR` or ``None`` when the reading is implausible, and
    ``reason`` then says why (``unreadable``, ``end_before_start``,
    ``too_long`` or ``wrong_year``).
    """
    start, end = _day(start), _day(end)
    if start is None:
        return None, "unreadable"
    end = end or start
    if end < start:
        return None, "end_before_start"
    if end - start > timedelta(days=MAX_EVENT_DAYS):
        return None, "too_long"
    if not year:
        return IN_YEAR, None
    year = int(year)
    if start.year == year:
        return IN_YEAR, None
    edge = (start.year == year - 1 and start.month == 12) or (start.year == year + 1 and start.month == 1)
    if edge and not lone:
        return EDGE_OF_YEAR, None
    return None, "wrong_year"


def record_order(cluster):
    """Records of a cluster in the priority order of :func:`build.pick`."""
    return sorted(cluster, key=lambda item: (item["official"], item["fetched_at"]), reverse=True)


def options_of(candidate):
    """Readings of the event dates one record offers, best first."""
    options = candidate.get("date_options")
    if options is None:
        options = [{"start": candidate.get("start"), "end": candidate.get("end"), "origin": "fields"}]
    return [option for option in options if option.get("start") or option.get("end")]


def choose(cluster, year, fix=None):
    """Event dates of an edition.

    Parameters
    ----------
    cluster
        Candidate records of the edition.
    year
        Edition year.
    fix
        The edition override, whose ``start`` and ``end`` win over sources.

    Returns
    -------
    A dict with ``start`` and ``end`` (ISO strings or ``None``), ``dropped``
    (true when sources gave dates but none was plausible) and ``provenance``
    (``ref``, ``origin``, ``fit`` and ``lone`` of the reading used, and
    ``rejected``: every implausible reading with its ``ref`` and ``reason``).
    """
    fix = fix or {}
    rejected = []
    kept = []
    seen = set()
    for candidate in record_order(cluster):
        for option in options_of(candidate):
            start = option.get("start") or option.get("end")
            end = option.get("end") or start
            key = (candidate["ref"], start, end)
            if key in seen:
                continue
            seen.add(key)
            lone = bool(option.get("lone"))
            reading = {"ref": candidate["ref"], "origin": option.get("origin", "fields"), "start": start, "end": end,
                       "lone": lone}
            if option.get("origin") == "override":
                kept.append(((0, 0, len(kept)), dict(reading, fit="override")))
                continue
            fit, reason = check(start, end, year, lone)
            if fit is None:
                rejected.append(dict(reading, reason=reason))
            else:
                kept.append(((fit != IN_YEAR, lone, len(kept)), dict(reading, fit=fit)))
    best = min(kept, key=lambda item: item[0])[1] if kept else None
    start = best["start"] if best else None
    end = best["end"] if best else None
    provenance = {
        "ref": best["ref"] if best else None,
        "origin": best["origin"] if best else None,
        "fit": best["fit"] if best else None,
        "lone": best["lone"] if best else None,
        "rejected": rejected,
    }
    overridden = bool(fix.get("start") or fix.get("end"))
    if overridden:
        start = fix.get("start") or start
        end = fix.get("end") or end
        if start is None or end is None or check(start, end, None)[0] is None:
            # A half override cannot be paired with a source date that
            # contradicts it, so the reviewer's day stands for both ends.
            start = end = fix.get("start") or fix.get("end")
        provenance.update({"ref": None, "origin": "override", "fit": "override"})
    return {"start": start, "end": end, "dropped": best is None and bool(rejected) and not overridden,
            "provenance": provenance}
