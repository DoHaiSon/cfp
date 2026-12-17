"""Fetch calls for papers from WikiCFP and write them as raw records.

WikiCFP (http://www.wikicfp.com) is a wiki of calls for papers. Its content
is licensed under CC BY-SA 3.0, so every record keeps ``source_url``, the
event page it came from. WikiCFP is an aggregator: anyone can post or edit a
call, so its dates are tentative (``official: false`` in
``data/taxonomy/sources.yaml``).

A run has two steps.

1. Discovery, set in ``pipeline/adapters/config/wikicfp.yaml``: the RSS feed
   and the first listing pages (ordered by deadline) of each chosen category,
   and a few searches (``vietnam`` ...). Events are deduplicated by their
   ``eventid``.
2. Event pages, one per event, for the full set of dates. robots.txt asks
   for 5 seconds between requests, so the number of event pages downloaded
   per run is capped. Event pages stay in the cache for days, so a daily run
   refreshes a rolling subset: events never fetched first, then those with
   the nearest upcoming deadline.

An event whose page could not be read in this run still gets a record built
from the listing fields (``When``, ``Where``, ``Deadline``), marked
``extra.partial: true``. No HTML is kept in the repository: ``original``
holds the parsed fields of the event page (or of the listing row).

Usage::

    python -m pipeline.adapters.wikicfp fetch [--limit N]
"""

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ElementTree
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

from . import milestone_order
from .http import PoliteClient, milestone, now_iso, raw_record, snapshot_check, write_jsonl

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "raw" / "wikicfp"
CONFIG_PATH = Path(__file__).resolve().parent / "config" / "wikicfp.yaml"
COVERAGE_PATH = ROOT / "data" / "review" / "series_coverage.json"
SOURCE = "wikicfp"
BASE = "http://www.wikicfp.com/cfp/"

# WikiCFP labels of the date rows on an event page, mapped to a milestone
# type. Rows with another label keep their label and get no type.
MILESTONE_LABELS = {
    "abstract registration due": "abstract",
    "submission deadline": "submission",
    "notification due": "notification",
    "final version due": "camera_ready",
}
# Rows of the event table that are not deadlines.
INFO_LABELS = {"when", "where"}
DATE_RE = re.compile(
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},\s*\d{4}")
NOT_GIVEN = {"", "n/a", "na", "tbd", "tba", "none"}
EVENT_LINK_RE = re.compile(r"event\.showcfp\?eventid=(\d+)(?:&(?:amp;)?copyownerid=(\d+))?")
LISTING_ROW_RE = re.compile(
    r'<a href="[^"]*event\.showcfp\?eventid=(?P<eventid>\d+)(?:&(?:amp;)?copyownerid=(?P<owner>\d+))?"[^>]*>'
    r"(?P<title>.*?)</a>(?:(?!</td>).)*</td>\s*<td[^>]*colspan=\"3\"[^>]*>(?P<name>.*?)</td>.*?</tr>\s*"
    r"<tr[^>]*>\s*<td[^>]*>(?P<when>.*?)</td>\s*<td[^>]*>(?P<where>.*?)</td>\s*<td[^>]*>(?P<deadline>.*?)</td>",
    re.S | re.I)
PAGES_RE = re.compile(r"Total of\s+(\d+)\s+CFPs in\s+(\d+)\s+pages", re.I)
TABLE_ROW_RE = re.compile(r"<tr[^>]*>\s*<th[^>]*>(?P<label>.*?)</th>\s*<td[^>]*>(?P<value>.*?)</td>", re.S | re.I)
START_DATE_RE = re.compile(r'<span[^>]*property="v:startDate"[^>]*content="(?P<iso>[^"]*)"[^>]*>(?P<text>.*?)</span>', re.S)
STRUCK_RE = re.compile(
    r"<(?P<tag>s|strike|del)\b[^>]*>(?P<a>.*?)</(?P=tag)>|<span[^>]*line-through[^>]*>(?P<b>.*?)</span>", re.S | re.I)
RSS_DESCRIPTION_RE = re.compile(r"^(?P<name>.*?)\s*\[(?P<where>[^\]]*)\]\s*\[(?P<when>[^\]]*)\]\s*$", re.S)
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
# A call for workshop, tutorial or other proposals is no call for papers:
# its dates are the proposal deadlines, and it would carry the parent
# conference's name onto the wrong edition (EuroS&P 2027 Workshops).
PROPOSAL_CALL_RE = re.compile(
    r"\bcall\s+for\s+(?:(?!papers?\b|contributions?\b|abstracts?\b)\w+\s+){0,3}proposals?\b"
    r"|\b(?:workshop|tutorial|special[\s-]+session|panel|demo|competition|challenge)s?"
    r"(?:\s+(?:and|&|/)\s+\w+)?\s+proposals?\b",
    re.I)
YEAR_TAIL_RE = re.compile(r"(?:[\s'’-]*((?:19|20)\d\d))+\s*$")


def clean(text):
    """Plain text from an HTML fragment.

    Parameters
    ----------
    text
        HTML fragment or text, or ``None``.

    Returns
    -------
    Text with tags removed, entities decoded and spaces collapsed, or ``None``
    when nothing is left.
    """
    if text is None:
        return None
    value = re.sub(r"<br\s*/?>", " ", str(text), flags=re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(html.unescape(value))
    value = re.sub(r"\s+", " ", value).strip()
    return value or None


def given(text):
    """Text, or ``None`` when WikiCFP writes ``N/A`` or leaves it empty.

    Parameters
    ----------
    text
        Cleaned text.

    Returns
    -------
    The text or ``None``.
    """
    if text is None or text.strip().lower() in NOT_GIVEN:
        return None
    return text


def event_url(eventid):
    """Event page address without the ``copyownerid`` of a user's list.

    Parameters
    ----------
    eventid
        WikiCFP event id.

    Returns
    -------
    The URL.
    """
    return f"{BASE}servlet/event.showcfp?eventid={eventid}"


def listing_url(category, page):
    """Category listing page address."""
    return f"{BASE}call?conference={urllib.parse.quote(category)}&page={page}"


def rss_url(category=None):
    """RSS feed of a category, or of the whole site."""
    if not category:
        return f"{BASE}rss"
    return f"{BASE}rss?cat={urllib.parse.quote(category)}"


def search_url(query, year="f"):
    """Search page address."""
    return f"{BASE}servlet/tool.search?q={urllib.parse.quote_plus(query)}&year={year}"


def parse_title(title):
    """Acronym and year from a WikiCFP title.

    Parameters
    ----------
    title
        Title such as ``CPSIoT 2027  2027 : 15th International Conference``
        or the short form of a listing link, ``IFAC INCOM SIMCA   2027``.

    Returns
    -------
    A tuple ``(acronym, year, name)``. The acronym is the part before the
    first `` : `` without the years WikiCFP appends and without bracketed
    notes; ``name`` is the rest of the title. Missing parts are ``None``.
    """
    text = clean(title)
    if not text:
        return None, None, None
    head, _, rest = text.partition(" : ")
    year = None
    tail = YEAR_TAIL_RE.search(head)
    if tail:
        year = int(tail.group(1))
        head = head[: tail.start()]
    head = re.sub(r"\[[^\]]*\]", " ", head)
    acronym = re.sub(r"\s+", " ", head).strip(" -:") or None
    return acronym, year, (rest.strip() or None)


def split_dates(fragment):
    """Current and earlier dates written in one cell.

    WikiCFP shows an extended deadline as the new date with the old one
    struck through or in brackets. The first date (or the one marked as the
    event date) is the current one, the others are earlier ones.

    Parameters
    ----------
    fragment
        HTML of the cell.

    Returns
    -------
    A tuple ``(at, iso, previous)``: the date text as written, the ISO date
    from the page's markup (or ``None``) and a list of earlier date texts.
    """
    fragment = fragment or ""
    at, iso = None, None
    marked = START_DATE_RE.search(fragment)
    if marked:
        at = clean(marked.group("text"))
        iso = marked.group("iso") or None
        fragment = fragment[: marked.start()] + " " + fragment[marked.end():]
    previous = []
    for struck in STRUCK_RE.finditer(fragment):
        for found in DATE_RE.findall(clean(struck.group("a") or struck.group("b")) or ""):
            if found not in previous:
                previous.append(found)
    fragment = STRUCK_RE.sub(" ", fragment)
    rest = clean(fragment) or ""
    found_dates = DATE_RE.findall(rest)
    if at is None:
        if found_dates:
            at = found_dates.pop(0)
        else:
            at = given(rest)
    for found in found_dates:
        if found != at and found not in previous:
            previous.append(found)
    return at, iso, previous


def parse_event(page_html):
    """Read an event page.

    Parameters
    ----------
    page_html
        HTML of ``servlet/event.showcfp?eventid=N``.

    Returns
    -------
    A dict with ``title``, ``name``, ``event_type``, ``start``, ``end``,
    ``homepage``, ``topics``, ``fields`` (label to plain text, the
    ``original`` of the record) and ``milestones``. ``None`` when the page
    has no event table.
    """
    text = page_html or ""
    rows = list(TABLE_ROW_RE.finditer(text))
    if not rows and "v:eventType" not in text:
        return None
    result = {"title": None, "name": None, "event_type": None, "start": None, "end": None,
              "homepage": None, "topics": [], "fields": {}, "milestones": []}
    head = re.search(r'property="v:description"[^>]*>(.*?)</span>', text, re.S)
    if head:
        result["title"] = clean(head.group(1))
    summary = re.search(r'property="dc:description"\s+content="([^"]*)"', text)
    if summary:
        result["name"] = clean(summary.group(1))
    event_type = re.search(r'property="v:eventType"\s+content="([^"]*)"', text)
    if event_type:
        result["event_type"] = clean(event_type.group(1))
    # The first startDate/endDate pair belongs to the event itself, in the h2.
    h2 = re.search(r"<h2>(.*?)</h2>", text, re.S)
    if h2:
        start = re.search(r'property="v:startDate"\s+content="(\d{4}-\d\d-\d\d)', h2.group(1))
        end = re.search(r'property="v:endDate"\s+content="(\d{4}-\d\d-\d\d)', h2.group(1))
        result["start"] = start.group(1) if start else None
        result["end"] = end.group(1) if end else None
    link = re.search(r"Link:\s*<a[^>]*href=\"([^\"]+)\"", text)
    if link:
        result["homepage"] = given(clean(link.group(1)))
    categories = re.search(r"<b>Categories</b></a>(.*?)</h5>", text, re.S)
    if categories:
        result["topics"] = [clean(name) for name in re.findall(r"<a[^>]*>(.*?)</a>", categories.group(1)) if clean(name)]
    fields = {}
    if result["title"]:
        fields["Title"] = result["title"]
    for row in rows:
        label = clean(row.group("label"))
        if not label:
            continue
        if label.lower() in INFO_LABELS:
            fields[label] = given(clean(row.group("value")))
            continue
        at, iso, previous = split_dates(row.group("value"))
        fields[label] = at
        if previous:
            fields[label + " (previous)"] = previous
        if at is None:
            continue
        entry = milestone(MILESTONE_LABELS.get(label.lower()), label, at, previous=previous)
        if iso:
            entry["iso"] = iso[:10]
        result["milestones"].append(entry)
    if result["homepage"]:
        fields["Link"] = result["homepage"]
    if result["topics"]:
        fields["Categories"] = list(result["topics"])
    result["fields"] = fields
    return result


def parse_listing(page_html):
    """Read the event rows of a category listing or search result page.

    Parameters
    ----------
    page_html
        HTML of ``call?conference=...`` or ``servlet/tool.search?...``.

    Returns
    -------
    A tuple ``(rows, last_page)``. Each row is a dict with ``eventid``,
    ``copyownerid``, ``short``, ``name``, ``when``, ``where``, ``deadline``
    and ``deadline_previous``. ``last_page`` is the page count WikiCFP
    states, or ``None``.
    """
    rows = []
    for match in LISTING_ROW_RE.finditer(page_html or ""):
        at, _, previous = split_dates(match.group("deadline"))
        rows.append({
            "eventid": match.group("eventid"),
            "copyownerid": match.group("owner"),
            "short": clean(match.group("title")),
            "name": clean(match.group("name")),
            "when": given(clean(match.group("when"))),
            "where": given(clean(match.group("where"))),
            "deadline": at,
            "deadline_previous": previous,
        })
    pages = PAGES_RE.search(page_html or "")
    return rows, (int(pages.group(2)) if pages else None)


def parse_rss(xml_text):
    """Read the items of a WikiCFP RSS 2.0 feed.

    Parameters
    ----------
    xml_text
        Feed document.

    Returns
    -------
    A list of dicts with ``eventid``, ``copyownerid``, ``title``, ``name``,
    ``when``, ``where`` and ``original`` (the item's own fields).
    """
    root = ElementTree.fromstring(xml_text)
    items = []
    for item in root.iter("item"):
        original = {child.tag: (child.text or "").strip() for child in item}
        link = original.get("link") or ""
        found = EVENT_LINK_RE.search(link)
        if not found:
            continue
        description = clean(original.get("description"))
        name, where, when = description, None, None
        parts = RSS_DESCRIPTION_RE.match(description or "")
        if parts:
            name = parts.group("name").strip() or None
            where = given(parts.group("where").strip())
            when = given(parts.group("when").strip())
        items.append({
            "eventid": found.group(1),
            "copyownerid": found.group(2),
            "title": clean(original.get("title")),
            "name": name,
            "when": when,
            "where": where,
            "original": original,
        })
    return items


def to_day(text):
    """Date of a WikiCFP date text such as ``Mar 31, 2027``, or ``None``."""
    if not text:
        return None
    for pattern in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(text.replace(".", "").strip(), pattern).date()
        except ValueError:
            continue
    return None


def record_from_event(eventid, parsed, listing, fetched_at):
    """Raw record from a parsed event page.

    Parameters
    ----------
    eventid
        WikiCFP event id.
    parsed
        Result of :func:`parse_event`.
    listing
        Discovery entry of the event (``copyownerid``, ``listed_in``).
    fetched_at
        ISO time of the download.

    Returns
    -------
    The ``cfp.raw/1`` record.
    """
    title = parsed["title"] or listing.get("title")
    acronym, year, title_name = parse_title(title)
    start, end, when = parsed["start"], parsed["end"], parsed["fields"].get("When")
    extra = {"copyownerid": listing.get("copyownerid"), "listed_in": sorted(listing.get("listed_in", [])),
             "event_type": parsed["event_type"], "partial": False,
             "license": "CC BY-SA 3.0, WikiCFP contributors"}
    if not dates_fit_year(year, start, when):
        extra["dates_other_year"] = when or f"{start} - {end}"
        start = end = when = None
    milestones = [{key: value for key, value in entry.items() if key != "iso"} for entry in parsed["milestones"]]
    milestones, moved, dropped = order_milestones(milestones, start, end)
    if moved:
        extra["dates_moved"] = moved
    if dropped:
        extra["dates_out_of_order"] = dropped
    return raw_record(
        SOURCE, eventid, fetched_at,
        source_url=event_url(eventid),
        title=title,
        acronym=acronym,
        year=year,
        name=parsed["name"] or title_name or listing.get("name"),
        location=parsed["fields"].get("Where"),
        start=start,
        end=end,
        when=when,
        homepage=parsed["homepage"],
        milestones=milestones,
        topics=parsed["topics"],
        extra=extra,
        original=parsed["fields"],
    )


def day_text(day):
    """WikiCFP form of a date, such as ``Mar 5, 2027``."""
    return f"{MONTHS[day.month - 1].title()} {day.day}, {day.year}"


def order_milestones(milestones, start=None, end=None):
    """Milestones of an event page put in a possible order.

    WikiCFP pages are typed by hand, and a date with the wrong year is a
    common mistake (``Notification Due: Jan 15, 2026`` for a conference in
    March 2027, or all deadlines a year after the event). Such dates are
    moved by one year when that puts the track in order and the date stays
    a plausible deadline; dates that still do not fit are taken out (see
    :mod:`pipeline.adapters.milestone_order`).

    Parameters
    ----------
    milestones
        Raw milestones of the page, ``at`` in WikiCFP form.
    start, end
        Event dates as ``YYYY-MM-DD``, or ``None``.

    Returns
    -------
    A tuple ``(milestones, moved, dropped)``: the milestones to keep,
    ``[{"type", "from", "to"}]`` for moved dates and ``[{"type", "at",
    "label"}]`` for dates taken out.
    """
    counts = {}
    for entry in milestones:
        counts[entry.get("type")] = counts.get(entry.get("type"), 0) + 1
    dates = {entry["type"]: to_day(entry.get("at")) for entry in milestones
             if entry.get("type") in milestone_order.ORDER and counts[entry["type"]] == 1 and to_day(entry.get("at"))}
    start_day = date.fromisoformat(start) if start else None
    end_day = date.fromisoformat(end) if end else None
    kept, moved, dropped = milestone_order.repair(dates, start_day, end_day, move_years=True)
    result, moved_notes, dropped_notes = [], [], []
    for entry in milestones:
        kind = entry.get("type")
        if kind in dropped:
            dropped_notes.append({"type": kind, "at": entry.get("at"), "label": entry.get("label")})
            continue
        if kind in moved:
            new_text = day_text(moved[kind][1])
            moved_notes.append({"type": kind, "from": entry.get("at"), "to": new_text})
            entry = dict(entry, at=new_text)
        result.append(entry)
    return result, moved_notes, dropped_notes


def dates_fit_year(year, start=None, when=None):
    """Whether event dates belong to the edition named in the title.

    WikiCFP pages are edited by hand and sometimes keep the dates of an old
    edition under a new title (``FCST 2027`` held on Feb 27, 2022). Dates
    count as fitting when they fall in the title's year, or in the December
    before it.

    Parameters
    ----------
    year
        Year from the title, or ``None``.
    start
        Start date as ``YYYY-MM-DD``, or ``None``.
    when
        Date text such as ``Feb 27, 2022 - Feb 28, 2022``, read when there
        is no start.

    Returns
    -------
    True when the dates fit or cannot be checked.
    """
    if not year:
        return True
    match = re.match(r"((?:19|20)\d\d)-(\d\d)", str(start or ""))
    if match:
        found, month = int(match.group(1)), int(match.group(2))
    else:
        years = re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", str(when or ""))
        if not years:
            return True
        found = int(years[0])
        # The month written before the first year ("Feb 27, 2026"); without
        # one, a date of the year before is not taken as a December date.
        named = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(?:\d{1,2}(?:st|nd|rd|th)?,?\s+)?"
                          + years[0], str(when), re.I)
        month = MONTHS.index(named.group(1).lower()) + 1 if named else 0
    return found == year or (found == year - 1 and month == 12)


def is_proposal_call(*texts):
    """Whether a title or name announces a call for proposals, not papers.

    A call that also asks for papers ("Call for Papers, Tutorial and
    Workshop Proposals") stays a call for papers.
    """
    joined = " ".join(text for text in texts if text)
    return bool(PROPOSAL_CALL_RE.search(joined)) and not re.search(r"\bpapers?\b", joined, re.I)


def event_year(record):
    """Year the event starts in, from ``start`` or the first year of ``when``."""
    match = re.match(r"((?:19|20)\d\d)-", str(record.get("start") or ""))
    if match:
        return int(match.group(1))
    years = re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", str(record.get("when") or ""))
    return int(years[0]) if years else None


def settle_december_years(records):
    """Give a December posting the year of its dates when the title's year is taken.

    :func:`dates_fit_year` lets an event in the December before the title's
    year keep that year (a conference on Dec 28, 2026 can be called 2027).
    When another posting of the same acronym and title year is held in the
    title's year itself, the December posting is the edition before it,
    typed with the next year's title: TOCS 2024 has a posting held Dec 15,
    2023 with 2023 deadlines and one held Dec 5, 2024. The December posting
    then takes the year of its dates, noted in ``extra.title_year``.

    Parameters
    ----------
    records
        Raw records of one run, changed in place.

    Returns
    -------
    The number of records given another year.
    """
    groups = {}
    for record in records:
        if record.get("acronym") and record.get("year"):
            groups.setdefault((re.sub(r"\W+", "", record["acronym"]).lower(), record["year"]), []).append(record)
    changed = 0
    for (_, year), postings in groups.items():
        if not any(event_year(record) == year for record in postings):
            continue
        for record in postings:
            if event_year(record) == year - 1:
                record["extra"]["title_year"] = year
                record["year"] = year - 1
                changed += 1
    return changed


def reconcile_postings(records):
    """Make several postings of one edition agree with the newest one.

    WikiCFP often holds a second posting of the same edition (same acronym,
    year and event dates), typed when the deadlines were extended. Each
    posting is in order on its own, but a date that the newer posting
    leaves out can contradict it: TOCS 2024 has an older posting with
    camera-ready Oct 15 and a newer one with the notification moved to
    Oct 20. A date of an older posting whose type the newest posting lacks
    is kept only when it fits the newest posting's dates; it is taken out
    otherwise and noted in ``extra.dates_out_of_order``. Dates of a type
    that the newest posting also has stay: they are the earlier values the
    normalizer counts as extensions.

    Parameters
    ----------
    records
        Raw records of one run, changed in place.

    Returns
    -------
    The number of dates taken out.
    """
    groups = {}
    for record in records:
        if not record.get("acronym") or not record.get("year") or not (record.get("when") or record.get("start")):
            continue
        key = (re.sub(r"\W+", "", record["acronym"]).lower(), record["year"],
               record.get("start") or re.sub(r"\s+", " ", record["when"]).strip().lower())
        groups.setdefault(key, []).append(record)
    removed = 0
    for postings in groups.values():
        if len(postings) < 2:
            continue
        postings.sort(key=lambda record: int(record["source_id"]) if str(record["source_id"]).isdigit() else 0)
        newest = postings[-1]
        dates = {entry["type"]: to_day(entry.get("at")) for entry in newest["milestones"]
                 if entry.get("type") in milestone_order.ORDER and to_day(entry.get("at"))}
        start = date.fromisoformat(newest["start"]) if newest.get("start") else None
        end = date.fromisoformat(newest["end"]) if newest.get("end") else None
        for record in postings[:-1]:
            kept = []
            for entry in record["milestones"]:
                kind, day = entry.get("type"), to_day(entry.get("at"))
                if (kind in milestone_order.ORDER and kind not in dates and day
                        and not milestone_order.fits(kind, day, dates, start, end)):
                    record["extra"].setdefault("dates_out_of_order", []).append(
                        {"type": kind, "at": entry.get("at"), "label": entry.get("label"),
                         "newer_posting": str(newest["source_id"])})
                    removed += 1
                    continue
                kept.append(entry)
            record["milestones"] = kept
    return removed


def record_from_listing(eventid, listing, fetched_at):
    """Raw record from the listing fields alone, for an event page not read.

    Parameters
    ----------
    eventid
        WikiCFP event id.
    listing
        Discovery entry with ``title``, ``name``, ``when``, ``where``,
        ``deadline`` and ``original``.
    fetched_at
        ISO time of the listing download.

    Returns
    -------
    The ``cfp.raw/1`` record with ``extra.partial`` true.
    """
    acronym, year, title_name = parse_title(listing.get("title"))
    when = listing.get("when")
    extra = {"copyownerid": listing.get("copyownerid"), "listed_in": sorted(listing.get("listed_in", [])),
             "partial": True, "license": "CC BY-SA 3.0, WikiCFP contributors"}
    if not dates_fit_year(year, when=when):
        extra["dates_other_year"] = when
        when = None
    milestones = []
    if listing.get("deadline"):
        # The listing column says only "Deadline", so no type is given.
        milestones.append(milestone(None, "Deadline", listing["deadline"],
                                    previous=listing.get("deadline_previous")))
    return raw_record(
        SOURCE, eventid, fetched_at,
        source_url=event_url(eventid),
        title=listing.get("title"),
        acronym=acronym,
        year=year,
        name=listing.get("name") or title_name,
        location=listing.get("where"),
        when=when,
        milestones=milestones,
        extra=extra,
        original=listing.get("original"),
    )


def merge_listing(events, row, origin):
    """Add one discovered event to the table, keeping the richest fields.

    Parameters
    ----------
    events
        Dict ``{eventid: entry}``, changed in place.
    row
        Dict from :func:`parse_listing` or :func:`parse_rss`.
    origin
        Where it was listed, such as ``category:signal processing``.
    """
    entry = events.setdefault(row["eventid"], {"listed_in": set(), "original": {}})
    entry["listed_in"].add(origin)
    if row.get("copyownerid") and not entry.get("copyownerid"):
        entry["copyownerid"] = row["copyownerid"]
    title = row.get("title")
    if not title and row.get("short"):
        title = row["short"] + (" : " + row["name"] if row.get("name") else "")
    for key, value in (("title", title), ("name", row.get("name")), ("when", row.get("when")),
                       ("where", row.get("where")), ("deadline", row.get("deadline")),
                       ("deadline_previous", row.get("deadline_previous"))):
        if value and not entry.get(key):
            entry[key] = value
    original = row.get("original") or {key: row.get(key) for key in ("short", "name", "when", "where", "deadline")}
    for key, value in original.items():
        if value not in (None, "", []) and key not in entry["original"]:
            entry["original"][key] = value


def place_matches(item, places):
    """Whether an item's place or title names one of the given places.

    Parameters
    ----------
    item
        Dict with ``where`` and ``title``.
    places
        Lower-case place names, such as ``vietnam`` or ``hanoi``.

    Returns
    -------
    True when one of them appears as a word.
    """
    text = f"{item.get('where') or ''} {item.get('title') or ''}".lower()
    return any(re.search(r"\b" + re.escape(place) + r"\b", text) for place in places)


def cache_state(client, url, max_age):
    """Whether a page is in the client's cache, and whether it is fresh.

    Parameters
    ----------
    client
        :class:`PoliteClient`.
    url
        Address.
    max_age
        Age under which the cached copy is used without a request.

    Returns
    -------
    ``"fresh"``, ``"stale"`` or ``"missing"``.
    """
    if not client.cache_dir:
        return "missing"
    body_path, meta_path = client._cache_paths(url)
    if not (body_path.exists() and meta_path.exists()):
        return "missing"
    try:
        saved = datetime.fromisoformat(json.loads(meta_path.read_text(encoding="utf-8"))["saved_at"])
    except (KeyError, TypeError, ValueError):
        return "stale"
    return "fresh" if datetime.now(timezone.utc) - saved < max_age else "stale"


def event_priority(entry, state, today):
    """Sort key for event pages that need a download.

    Events never fetched come first, then those with the nearest upcoming
    deadline; past or unknown deadlines come last.

    Parameters
    ----------
    entry
        Discovery entry.
    state
        Result of :func:`cache_state`.
    today
        Current date.

    Returns
    -------
    A tuple usable as a sort key.
    """
    day = to_day(entry.get("deadline"))
    if day is None:
        bucket, distance = 1, 0
    elif day >= today:
        bucket, distance = 0, (day - today).days
    else:
        bucket, distance = 2, (today - day).days
    return (0 if state == "missing" else 1, bucket, distance)


def missing_series(path=COVERAGE_PATH, statuses=("missing", "stale")):
    """Well-known series the coverage check found missing from the data.

    Parameters
    ----------
    path
        ``data/review/series_coverage.json`` written by ``pipeline.coverage``.
    statuses
        Coverage statuses that ask for a search.

    Returns
    -------
    A list of dicts with ``acronym`` and ``name``, missing series first. An
    absent or unreadable file gives an empty list.
    """
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    found = [item for item in report.get("series") or [] if item.get("status") in statuses and item.get("acronym")]
    found.sort(key=lambda item: (statuses.index(item["status"]), item["acronym"]))
    return [{"acronym": item["acronym"], "name": item.get("name") or ""} for item in found]


def matches_series(row, series):
    """Whether a WikiCFP listing row is an edition of a given series.

    The acronym in the row's title must equal the series acronym, ignoring
    case and punctuation, and the names must share enough words, so that a
    search for ``ACC`` keeps the American Control Conference and drops other
    events called ACC.

    Parameters
    ----------
    row
        Dict from :func:`parse_listing`.
    series
        Dict with ``acronym`` and ``name``.

    Returns
    -------
    ``True`` or ``False``.
    """
    from pipeline.coverage import norm, similar

    acronym, _, _ = parse_title(row.get("short") or row.get("title") or "")
    if norm(acronym) != norm(series["acronym"]):
        return False
    return similar(row.get("name") or "", series.get("name") or "")


def load_config(path=CONFIG_PATH):
    """Read the discovery settings.

    Parameters
    ----------
    path
        YAML file.

    Returns
    -------
    The settings dict.
    """
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


class Budget:
    """Counts network requests against a cap and a time limit.

    Parameters
    ----------
    client
        :class:`PoliteClient`, whose log counts the requests made.
    max_requests
        Requests allowed.
    deadline
        ``time.monotonic()`` value after which no new request is made.
    """

    def __init__(self, client, max_requests, deadline):
        self.client = client
        self.left = max_requests
        self.deadline = deadline
        self.skipped = 0

    def get(self, url, max_age):
        """Download through the cache when the budget allows.

        Parameters
        ----------
        url
            Address.
        max_age
            Cache age for this page.

        Returns
        -------
        The response, or ``None`` when the page needs a request and the
        budget or the time is used up.
        """
        if cache_state(self.client, url, max_age) != "fresh":
            if self.left <= 0 or time.monotonic() > self.deadline:
                self.skipped += 1
                return None
        before = len(self.client.log)
        response = self.client.get(url, max_age=max_age)
        self.left -= len(self.client.log) - before
        return response


def discover(client, config, deadline, log, today):
    """Collect events from RSS feeds, searches and category listings.

    Parameters
    ----------
    client
        :class:`PoliteClient`.
    config
        Settings from :func:`load_config`.
    deadline
        ``time.monotonic()`` value after which no new request is made.
    log
        Dict of run counters, changed in place.
    today
        Current date; a listing page whose deadlines are all before it ends
        its category.

    Returns
    -------
    A dict ``{eventid: entry}``.
    """
    events = {}
    budget = Budget(client, int(config.get("max_listing_requests", 100)), deadline)
    fresh = timedelta(hours=float(config.get("listing_max_age_hours", 20)))
    deep = timedelta(hours=float(config.get("deep_page_max_age_hours", 72)))
    categories = [item if isinstance(item, dict) else {"name": item} for item in config.get("categories") or []]
    feeds = [(item["name"], rss_url(item["name"])) for item in categories if item.get("rss", True)]
    if config.get("all_feed"):
        feeds.append(("all", rss_url()))
    # The site-wide feed covers every field, so only its items held in one of
    # these places are kept (events of interest anywhere come from categories).
    places = [str(place).lower() for place in config.get("all_feed_places") or []]
    for name, url in feeds:
        response = budget.get(url, fresh)
        if response is None or not response.ok:
            continue
        log["rss"] += 1
        try:
            items = parse_rss(response.text)
        except ElementTree.ParseError:
            log["errors"].append(f"rss {name}: not XML")
            continue
        for item in items:
            if name == "all" and places and not place_matches(item, places):
                continue
            merge_listing(events, item, f"rss:{name}")
    for query in config.get("searches") or []:
        response = budget.get(search_url(query, config.get("search_year", "f")), fresh)
        if response is None or not response.ok:
            continue
        log["searches"] += 1
        rows, _ = parse_listing(response.text)
        log["search_hits"][query] = len(rows)
        for row in rows:
            merge_listing(events, row, f"search:{query}")
    # Well-known series that the coverage check found missing: one search for
    # each acronym, keeping only rows of that series.
    wanted = config.get("missing_series") or {}
    if wanted and wanted.get("enabled", True):
        limit = int(wanted.get("max_searches", 40))
        for series in missing_series(wanted.get("file") or COVERAGE_PATH)[:limit]:
            response = budget.get(search_url(series["acronym"], config.get("search_year", "f")), fresh)
            if response is None or not response.ok:
                continue
            log["searches"] += 1
            rows, _ = parse_listing(response.text)
            kept = [row for row in rows if matches_series(row, series)]
            log["series_hits"][series["acronym"]] = len(kept)
            for row in kept:
                merge_listing(events, row, f"series:{series['acronym']}")
    default_pages = int(config.get("listing_pages", 3))
    fresh_pages = int(config.get("fresh_pages", 2))
    # Breadth first: page 1 of every category, then page 2, so that a used up
    # budget drops deep pages rather than whole categories.
    active = {item["name"]: int(item.get("pages", default_pages)) for item in categories}
    page = 1
    while active:
        for name in list(active):
            if page > active[name]:
                del active[name]
                continue
            response = budget.get(listing_url(name, page), fresh if page <= fresh_pages else deep)
            if response is None or not response.ok:
                del active[name]
                continue
            log["listing_pages"] += 1
            rows, last_page = parse_listing(response.text)
            for row in rows:
                merge_listing(events, row, f"category:{name}")
            days = [to_day(row["deadline"]) for row in rows]
            # Stop at an empty page, the last page, or a page of past deadlines.
            if not rows or (last_page and page >= last_page) or all(day and day < today for day in days):
                del active[name]
        page += 1
    log["listing_skipped"] = budget.skipped
    return events


def fetch(config, client, max_events=None, out_dir=OUT_DIR, today=None):
    """Run discovery, read event pages and write the day's JSONL.

    Parameters
    ----------
    config
        Settings from :func:`load_config`.
    client
        :class:`PoliteClient`.
    max_events
        Overrides ``max_event_requests``.
    out_dir
        Folder for ``<YYYY-MM-DD>.jsonl``, or ``None`` to write nothing.
    today
        Date used to rank deadlines, defaults to the current UTC date.

    Returns
    -------
    A tuple ``(records, log)``.
    """
    log = {"rss": 0, "searches": 0, "search_hits": {}, "series_hits": {}, "listing_pages": 0, "listing_skipped": 0,
           "event_pages": 0, "event_requests": 0, "event_skipped": 0, "partial": 0, "proposal_calls": 0,
           "december_years": 0, "postings_reconciled": 0, "errors": []}
    deadline = time.monotonic() + 60 * float(config.get("max_minutes", 35))
    today = today or datetime.now(timezone.utc).date()
    events = discover(client, config, deadline, log, today)
    fetched_at = now_iso()
    event_age = timedelta(hours=float(config.get("event_max_age_hours", 144)))
    limit = int(config.get("max_event_requests", 250) if max_events is None else max_events)
    states = {eventid: cache_state(client, event_url(eventid), event_age) for eventid in events}
    order = sorted(events, key=lambda eventid: (states[eventid] == "fresh",
                                                event_priority(events[eventid], states[eventid], today), eventid))
    budget = Budget(client, limit, deadline)
    records = []
    for eventid in order:
        entry = events[eventid]
        if is_proposal_call(entry.get("title"), entry.get("name")):
            log["proposal_calls"] += 1
            continue
        response = budget.get(event_url(eventid), event_age)
        parsed = parse_event(response.text) if response is not None and response.ok else None
        if response is not None and not response.ok:
            log["errors"].append(f"event {eventid}: HTTP {response.status}")
        if parsed and is_proposal_call(parsed["title"], parsed["name"]):
            log["proposal_calls"] += 1
        elif parsed:
            log["event_pages"] += 1
            records.append(record_from_event(eventid, parsed, entry, fetched_at))
        else:
            log["partial"] += 1
            records.append(record_from_listing(eventid, entry, fetched_at))
    log["december_years"] = settle_december_years(records)
    log["postings_reconciled"] = reconcile_postings(records)
    log["event_requests"] = limit - budget.left
    log["event_skipped"] = budget.skipped
    log["not_written"] = None
    if out_dir is not None and records:
        path = Path(out_dir) / f"{fetched_at[:10]}.jsonl"
        problem = snapshot_check(records, path) if max_events is None else None
        if problem:
            # A run that lost most pages keeps the earlier files as they are.
            log["not_written"] = problem
        else:
            write_jsonl(records, path)
    return records, log


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code: 0 when WikiCFP answered, 1 when nothing could be read.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("fetch", help="download and write data/raw/wikicfp/<date>.jsonl")
    run.add_argument("--limit", type=int, default=None, help="event page downloads at most (overrides the config)")
    run.add_argument("--config", default=str(CONFIG_PATH), help="settings file")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    client = PoliteClient(min_delay=5.0)
    records, log = fetch(config, client, max_events=args.limit, out_dir=OUT_DIR)
    summary = client.summary()
    print(f"wikicfp: {len(records)} records ({log['event_pages']} from event pages, {log['partial']} partial)")
    print(f"  rss feeds read: {log['rss']}, searches: {log['searches']} {log['search_hits']}, "
          f"missing series found: {sum(1 for hits in log['series_hits'].values() if hits)}"
          f"/{len(log['series_hits'])}, listing pages: {log['listing_pages']} (skipped for budget: {log['listing_skipped']})")
    print(f"  event page requests: {log['event_requests']} (skipped for budget: {log['event_skipped']})")
    print(f"  HTTP status counts: {summary}")
    for error in log["errors"][:20]:
        print(f"  {error}")
    if log.get("not_written"):
        print(f"wikicfp: not written, {log['not_written']}", file=sys.stderr)
        return 1
    if records:
        print(f"  wrote {OUT_DIR / (records[0]['fetched_at'][:10] + '.jsonl')}")
    answered = log["rss"] + log["searches"] + log["listing_pages"] + log["event_pages"]
    if not answered:
        print("wikicfp: source unreachable or refused", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
