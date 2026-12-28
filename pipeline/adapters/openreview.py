"""Fetch venues and submission deadlines from OpenReview's public API v2.

OpenReview is the submission system of many venues (ICLR, NeurIPS, ICML,
their workshops, ACL workshops, ...). Its API at ``https://api2.openreview.net``
answers without login. ``robots.txt`` there only disallows ``/*?*email=``.

One run

1. reads ``/groups?id=active_venues``, a list of about a thousand venue ids
   such as ``ICLR.cc/2027/Conference`` or
   ``ACM.org/CHI/2026/Workshop/Human-Agent_Collaboration``,
2. optionally reads ``/invitations?invitee=~&pastdue=false&type=notes``, the
   invitations open to any user right now, to find more venues and reuse
   their submission invitations (the step is skipped when the API refuses it),
3. keeps the ids that are events of the current, next or previous year
   (see :func:`skip_reason`) and, in order of priority, reads for each venue
   its group (``/groups?id=<venue>``) and its submission invitation
   (``/invitations?id=<venue>/-/Submission&expired=true``), plus the
   ``Full_Submission`` invitation when the group names one. Main events of
   series ranked in ``data/raw/rankings`` (latest ICORE, then CORE2023) come
   first, A* before A, B and C, then venues open now, then the rest.

The API allows 20 requests a minute (``ratelimit-policy: 20;w=60``), so the
client waits at least 3.2 s between requests and a run stops after a request
cap (400 by default). Group answers are cached for 14 days and invitations of
venues closed for more than two weeks too, so a warm cache survives the
weekly sync schedule and covers far more venues per run. Venues are rotated
day by day inside each priority tier.

Deadlines come from the invitation's ``duedate`` (epoch milliseconds) and are
written as ISO 8601 UTC. ``expdate`` is the hard close of the form and only
goes to ``extra``. No email address is ever stored.

Usage::

    python -m pipeline.adapters.openreview fetch [--limit N] [--cap 400]
"""

import argparse
import csv
import json
import re
import sys
import time
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from pipeline.adapters.http import (
    PoliteClient,
    merge_with_previous,
    milestone,
    now_iso,
    raw_record,
    snapshot_check,
    write_jsonl,
)
from pipeline.normalize.extract import classify_milestone

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "raw" / "openreview"
SOURCE = "openreview"
API = "https://api2.openreview.net"
SITE = "https://openreview.net"
ACTIVE_URL = f"{API}/groups?id=active_venues"
OPEN_URL = f"{API}/invitations?invitee=~&pastdue=false&type=notes"
MIN_DELAY = 3.2
REQUEST_CAP = 400
TIME_BUDGET_MINUTES = 30  # the workflow step stops at 35
GROUP_MAX_AGE = timedelta(days=14)
CLOSED_MAX_AGE = timedelta(days=14)
CLOSED_AFTER = timedelta(days=14)

YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d\d)(?!\d)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Ids that are not events with a paper deadline: newsletters, proceedings
# volumes, calls for workshop or tutorial proposals, awards, book chapters,
# schools, seminars, mentoring programmes, ARR commitment duplicates of a
# workshop, internal reviews and preprint servers.
SKIP_RE = re.compile(
    r"(?<![A-Za-z])(Newsletter|Postproceedings|Proposals?|Awards?|Prize|Prix|Call_for_Chapters|"
    r"Summer_School|MLSS|Course|Seminar|Grad_App|Grad_Mentor|Mentorship|ARR_Commitment|"
    r"Internal_Review|Anonymous_Preprint|Affinity_Support\w*)(?![A-Za-z])", re.I)
# ACL Rolling Review cycles (aclweb.org/ACL/ARR/2027/January) are review
# cycles, not events.
ARR_CYCLE_RE = re.compile(r"(?:^|/)ARR(?:/|$)")
# University course pages: an academic domain together with a term or a
# course code such as HKUST.edu/2024/AIAA5027 or hanyang.ac.kr/HYU/2026/CSE4057.
ACADEMIC_RE = re.compile(r"\.edu(?:\.|/|$)|\.ac\.[a-z]{2}(?:/|$)|Universit", re.I)
TERM_RE = re.compile(r"(?<![A-Za-z])(Fall|Spring|Autumn|Winter)(?![A-Za-z])", re.I)
COURSE_CODE_RE = re.compile(r"(?<![A-Za-z])[A-Z]{2,5}[-_]?\d{3,5}(?!\d)")
INSTITUTION_RE = re.compile(r"Universit|College|Institute", re.I)
# A term with its year as one id segment ("Spring_2027"), which conferences
# never use: with a course code it is a course on any domain (SFU.ca/Spring_2027/CMPT105W).
TERM_YEAR_RE = re.compile(r"(?<![A-Za-z])(Fall|Spring|Autumn|Winter|Summer)[_ -]?(?:19|20)\d\d(?!\d)", re.I)
KIND_WORDS = {
    "conference": "conference", "symposium": "symposium", "workshop": "workshop",
    "meeting": "meeting", "annual_meeting": "meeting",
}
# Last id segments that name the main paper track of an event.
MAIN_SUFFIXES = {
    "conference", "symposium", "meeting", "annual_meeting", "edition", "main_track",
    "conference_track", "conference_regular_track", "conference_long_papers",
}
SUBTITLE_RE = re.compile(r"^\s*(?P<acr>.+?)[\s'’-]*(?P<year>(?:19|20)\d\d)(?!\d)\s*(?P<rest>.*)$")
# "Abstract Registration: May 05 2026 11:59AM UTC-0" inside the group's date text.
DATE_LABEL_RE = re.compile(r"(?:^|[,;\n|]\s*)(?P<label>[A-Za-z][A-Za-z0-9 /&()'-]{2,60}?)\s*:\s+")
MONTH_OR_YEAR_RE = re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b|(?<!\d)(?:19|20)\d\d(?!\d)", re.I)


def no_email(value):
    """Remove email addresses from a value, recursively.

    Parameters
    ----------
    value
        String, list, dict or any other value.

    Returns
    -------
    The value with every email address replaced by ``[email removed]``.
    """
    if isinstance(value, str):
        return EMAIL_RE.sub("[email removed]", value)
    if isinstance(value, list):
        return [no_email(item) for item in value]
    if isinstance(value, dict):
        return {key: no_email(item) for key, item in value.items()}
    return value


def clean_text(value):
    """Stripped text without email addresses, or ``None``.

    Parameters
    ----------
    value
        Any value from the API.

    Returns
    -------
    A non-empty string, or ``None``.
    """
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", no_email(value)).strip()
    if not text or text == "[email removed]":
        return None
    return text


def epoch_iso(value):
    """ISO 8601 UTC text for an epoch time in milliseconds.

    Parameters
    ----------
    value
        Milliseconds since 1970, as OpenReview writes ``duedate``.

    Returns
    -------
    Text such as ``2026-09-19T11:59:00Z``, or ``None``.
    """
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        return None
    moment = datetime.fromtimestamp(value / 1000, timezone.utc).replace(microsecond=0)
    return moment.isoformat().replace("+00:00", "Z")


def epoch_date(value):
    """ISO date (UTC) for an epoch time in milliseconds.

    Parameters
    ----------
    value
        Milliseconds since 1970.

    Returns
    -------
    Text such as ``2027-04-26``, or ``None``.
    """
    text = epoch_iso(value)
    return text[:10] if text else None


def content_value(content, key):
    """Value of one field of an OpenReview ``content`` dict.

    Parameters
    ----------
    content
        ``content`` of a group or invitation, where each field is
        ``{"value": ...}``.
    key
        Field name.

    Returns
    -------
    The value, or ``None``.
    """
    field = (content or {}).get(key)
    if isinstance(field, dict):
        return field.get("value")
    return None


def id_year(venue_id):
    """Edition year written in a venue id.

    Parameters
    ----------
    venue_id
        Id such as ``ICLR.cc/2027/Conference``.

    Returns
    -------
    The first four-digit year of the id, or ``None``.
    """
    match = YEAR_RE.search(venue_id or "")
    return int(match.group(1)) if match else None


def skip_reason(venue_id, current_year):
    """Why a venue id is not fetched, or ``None`` when it is kept.

    The filter is conservative: only ids that are clearly not events with a
    paper deadline are dropped.

    Parameters
    ----------
    venue_id
        OpenReview group id.
    current_year
        Year of the run.

    Returns
    -------
    A short reason (``no year``, ``old``, ``non-event``, ``review cycle``,
    ``course``) or ``None``.
    """
    year = id_year(venue_id)
    if year is None:
        # Journals (TMLR, JMLR, ...) and standing groups have no edition year.
        return "no year"
    if year < current_year - 1:
        return "old"
    if SKIP_RE.search(venue_id):
        return "non-event"
    if ARR_CYCLE_RE.search(venue_id):
        return "review cycle"
    if is_course(venue_id):
        return "course"
    return None


def is_course(venue_id):
    """Whether a venue id is a university course, not an event.

    Parameters
    ----------
    venue_id
        OpenReview group id.

    Returns
    -------
    ``True`` for an academic domain with a term or a course code after it
    (``HKUST.edu/2024/AIAA5027``), and for a term with its year next to a
    course code on any domain (``SFU.ca/Spring_2027/CMPT105W``).
    """
    tail = venue_id.split("/", 1)[1] if "/" in venue_id else ""
    if ACADEMIC_RE.search(venue_id) and (TERM_RE.search(tail) or COURSE_CODE_RE.search(tail)):
        return True
    return bool(TERM_YEAR_RE.search(tail) and COURSE_CODE_RE.search(tail))


def strip_domain(segment):
    """``ICLR.cc`` becomes ``ICLR``.

    Parameters
    ----------
    segment
        First segment of a venue id.

    Returns
    -------
    The part before the first dot.
    """
    return segment.split(".", 1)[0]


def words(segment):
    """Id segment as words: ``Demo_Track`` becomes ``Demo Track``.

    Parameters
    ----------
    segment
        One segment of a venue id.

    Returns
    -------
    The text with underscores turned into spaces.
    """
    return re.sub(r"\s+", " ", segment.replace("_", " ")).strip()


def parse_venue_id(venue_id):
    """Structure of a venue id: acronym, year, kind, parent and track.

    Parameters
    ----------
    venue_id
        Id such as ``ICLR.cc/2027/Conference``,
        ``ACM.org/CHI/2026/Workshop/Human-Agent_Collaboration`` or
        ``NeurIPS.cc/2026/Position_Paper_Track``.

    Returns
    -------
    A dict with ``acronym``, ``year``, ``kind``, ``parent``, ``host`` (the
    host event acronym) and ``track``. Unknown parts are ``None``; ``track``
    is ``main`` unless the id names a track of a larger event.
    """
    segments = [part for part in (venue_id or "").split("/") if part]
    result = {"acronym": None, "year": None, "kind": None, "parent": None, "host": None, "track": "main"}
    index = next((i for i, part in enumerate(segments) if re.fullmatch(r"(?:19|20)\d\d", part)), None)
    if index is None:
        result["year"] = id_year(venue_id)
        return result
    year = int(segments[index])
    prefix, suffix = segments[:index], segments[index + 1:]
    result["year"] = year
    for part in prefix:
        if part.lower() in KIND_WORDS:
            result["kind"] = KIND_WORDS[part.lower()]
    names = [part for part in prefix if "." not in part and part.lower() not in KIND_WORDS
             and not INSTITUTION_RE.search(part)]
    host = names[-1] if names else None
    if host is None and prefix and not any(INSTITUTION_RE.search(part) for part in prefix):
        host = strip_domain(prefix[0])
    result["host"] = host
    if suffix and suffix[0].lower() == "workshop":
        result["kind"] = "workshop"
        if len(suffix) > 1:
            result["acronym"] = words("/".join(suffix[1:]))
            result["parent"] = f"{host} {year}" if host else None
        else:
            result["acronym"] = host
        return result
    result["acronym"] = host
    if not suffix:
        return result
    first = suffix[0].lower()
    if len(suffix) == 1 and first in MAIN_SUFFIXES:
        result["kind"] = KIND_WORDS.get(first, result["kind"] or ("conference" if first.startswith("conference") else None))
        return result
    if host is None and len(suffix) == 1:
        # umass.edu/University_of_Massachusetts/2027/FASAL: the last segment
        # is the event's own name.
        result["acronym"] = words(suffix[0])
        if re.search(r"(?<![A-Za-z])Workshop(?![A-Za-z])", suffix[0], re.I):
            result["kind"] = "workshop"
        return result
    if (len(suffix) == 1 and re.search(r"(?<![A-Za-z])Workshop(?![A-Za-z])", suffix[0], re.I)
            and not re.search(r"Track$", suffix[0], re.I)):
        # nju.edu.cn/NJU/2026/UG_AI_Workshop: a workshop of its own.
        result["acronym"] = words(suffix[0])
        result["kind"] = "workshop"
        return result
    result["track"] = words(" ".join(suffix))
    return result


def parse_subtitle(subtitle):
    """Acronym and year from a group subtitle such as ``ICLR 2027``.

    Parameters
    ----------
    subtitle
        ``content.subtitle`` of the venue group.

    Returns
    -------
    A tuple ``(acronym, year)``. The acronym is ``None`` when the text before
    the year is not short enough to be one.
    """
    text = clean_text(subtitle)
    if not text:
        return None, None
    match = SUBTITLE_RE.match(text)
    if not match:
        return None, None
    acronym = match.group("acr").strip(" -:,")
    if not acronym or len(acronym) > 30 or len(acronym.split()) > 3 or acronym.lower().startswith("the "):
        acronym = None
    return acronym, int(match.group("year"))


def parse_date_text(text):
    """Read the group's free ``date`` text.

    Some venues write their deadlines there (``Submission Start: Apr 15 2026
    12:00PM UTC-0, Abstract Registration: May 05 2026 11:59AM UTC-0,
    Submission Deadline: May 07 2026 11:59AM UTC-0``), others the event
    dates.

    Parameters
    ----------
    text
        ``content.date`` of the venue group.

    Returns
    -------
    A tuple ``(deadlines, when)``. ``deadlines`` is a list of
    ``(label, date text)`` pairs in source order, without the opening of the
    submission form. ``when`` is the text itself when it holds no labelled
    deadline but looks like a date, else ``None``.
    """
    text = clean_text(text)
    if not text:
        return [], None
    labels = list(DATE_LABEL_RE.finditer(text))
    deadlines = []
    for number, match in enumerate(labels):
        end = labels[number + 1].start() if number + 1 < len(labels) else len(text)
        value = text[match.end():end].strip(" ,;.|")
        label = match.group("label").strip()
        if not value or not MONTH_OR_YEAR_RE.search(value):
            continue
        if re.search(r"\b(start|starts|open|opens|begin|begins)\b", label, re.I):
            continue
        deadlines.append((label, value))
    if labels:
        return deadlines, None
    return [], text if MONTH_OR_YEAR_RE.search(text) else None


def trimmed_invitation(invitation):
    """The fields of an invitation that the record uses.

    Parameters
    ----------
    invitation
        Invitation dict from the API, or ``None``.

    Returns
    -------
    A small dict, or ``None``.
    """
    if not invitation:
        return None
    keys = ("id", "domain", "cdate", "duedate", "expdate", "tmdate")
    return no_email({key: invitation.get(key) for key in keys if invitation.get(key) is not None})


GROUP_KEYS = ("title", "subtitle", "website", "location", "start_date", "date", "submission_id",
              "full_submission_invitation_id")


def build_record(venue_id, group, invitation, full_invitation, fetched_at, open_now=False):
    """Raw record for one venue.

    Parameters
    ----------
    venue_id
        OpenReview group id of the venue.
    group
        Group dict from ``/groups?id=<venue>``.
    invitation
        Submission invitation dict, or ``None`` when it does not exist yet.
    full_invitation
        ``Full_Submission`` invitation dict, or ``None``.
    fetched_at
        ISO time of the download.
    open_now
        True when the submission invitation was listed as open.

    Returns
    -------
    A ``cfp.raw/1`` record dict.
    """
    content = (group or {}).get("content") or {}
    parsed = parse_venue_id(venue_id)
    title = clean_text(content_value(content, "title"))
    subtitle = clean_text(content_value(content, "subtitle"))
    sub_acronym, sub_year = parse_subtitle(subtitle)
    acronym = parsed["acronym"]
    if parsed["track"] != "main":
        # A track keeps the host's acronym from its id so that it merges
        # with the main event as one more track.
        acronym = acronym or sub_acronym
    elif parsed["parent"]:
        # A workshop subtitle may name the host ("ICLR 2027 Workshop ..."):
        # then the workshop's own id segment is the better acronym.
        if sub_acronym and sub_acronym.lower() != (parsed["host"] or "").lower():
            acronym = sub_acronym
    elif sub_acronym:
        acronym = sub_acronym
    year = parsed["year"] or sub_year
    track = parsed["track"]

    milestones = []
    due = epoch_iso((invitation or {}).get("duedate"))
    full_due = epoch_iso((full_invitation or {}).get("duedate"))
    if full_due:
        milestones.append(milestone("submission", "Full paper deadline (OpenReview)", full_due, track, "UTC"))
        if due and due != full_due:
            milestones.append(milestone("abstract", "Abstract registration deadline (OpenReview)", due, track, "UTC"))
    elif due:
        milestones.append(milestone("submission", "Submission deadline (OpenReview)", due, track, "UTC"))
    covered = {entry["type"] for entry in milestones}
    deadlines, when = parse_date_text(content_value(content, "date"))
    for label, value in deadlines:
        milestone_type = classify_milestone(label)
        if milestone_type in covered:
            continue
        milestones.append(milestone(None, label, value, track))

    start = None
    start_value = content_value(content, "start_date")
    if isinstance(start_value, (int, float)) and not isinstance(start_value, bool):
        start = epoch_date(start_value)
    elif isinstance(start_value, str) and clean_text(start_value):
        text = clean_text(start_value)
        if re.search(r"\d\s*[-–]\s*\d|\bto\b", text) and not when:
            when = text
        else:
            start = text

    # OpenReview's start_date is often when the venue opened for submissions,
    # not when the event starts. An event cannot start before its own
    # submission deadline, so such a date is kept only in extra.
    start_reported = None
    deadline_days = sorted(str(entry.get("at"))[:10] for entry in milestones
                           if entry.get("type") in ("submission", "abstract") and entry.get("at"))
    if start and deadline_days and re.match(r"\d{4}-\d\d-\d\d", str(start)) and str(start)[:10] < deadline_days[0]:
        start_reported, start = start, None

    # The year in the venue id is the year the group was made, which can be
    # the year before the event (SPELLL.org/2026/Tutorial runs in 2027). The
    # year the event's own dates agree on wins.
    id_year = year
    dated = dated_year(start, when, deadline_days, year)
    if dated and year and dated != year:
        year = dated

    homepage = clean_text(content_value(content, "website"))
    if homepage and not re.match(r"https?://", homepage, re.I):
        homepage = "https://" + homepage if re.match(r"[\w-]+(\.[\w-]+)+(/|$)", homepage) else None
    original = {"group": {"id": (group or {}).get("id", venue_id),
                          "content": {key: content_value(content, key) for key in GROUP_KEYS
                                      if content_value(content, key) not in (None, "")}}}
    original = no_email(original)
    if invitation:
        original["invitation"] = trimmed_invitation(invitation)
    if full_invitation:
        original["full_invitation"] = trimmed_invitation(full_invitation)
    extra = {
        "venue_id": venue_id,
        "invitation_id": (invitation or {}).get("id"),
        "cdate": epoch_iso((invitation or {}).get("cdate")),
        "expdate": epoch_iso((invitation or {}).get("expdate")),
        "full_invitation_id": (full_invitation or {}).get("id"),
        "full_expdate": epoch_iso((full_invitation or {}).get("expdate")),
        "date_text": clean_text(content_value(content, "date")),
        "open_now": bool(open_now),
    }
    if start_reported:
        extra["start_date_before_deadline"] = start_reported
    if id_year != year:
        extra["year_in_venue_id"] = id_year
    return raw_record(
        SOURCE, venue_id, fetched_at,
        source_url=f"{SITE}/group?id={urllib.parse.quote(venue_id, safe='/')}",
        title=subtitle or title,
        acronym=acronym,
        year=year,
        name=title,
        kind=parsed["kind"],
        parent=parsed["parent"],
        location=clean_text(content_value(content, "location")),
        start=start,
        when=when,
        homepage=homepage,
        milestones=milestones,
        extra=extra,
        original=original,
    )


def dated_year(start, when, deadline_days, id_year=None):
    """Year of an event according to its own dates, or ``None``.

    Parameters
    ----------
    start
        Start date, ISO when known.
    when
        Date range text.
    deadline_days
        Sorted ISO days of its submission and abstract deadlines.
    id_year
        Year in the venue id.

    Returns
    -------
    The start's year; else the last year the date text names; else the year
    of the last deadline when that is later than ``id_year``, since an
    event is not held before its deadlines (a deadline in the year before
    the event is normal and says nothing).
    """
    match = re.match(r"((?:19|20)\d\d)-(\d\d)", str(start or ""))
    if match:
        found = int(match.group(1))
        # An edition may start in the December before its year.
        if id_year is not None and found == id_year - 1 and match.group(2) == "12":
            return id_year
        return found
    years = re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", str(when or ""))
    if years:
        return int(years[-1])
    if deadline_days:
        found = re.match(r"((?:19|20)\d\d)", deadline_days[-1])
        if found and (id_year is None or int(found.group(1)) > id_year):
            return int(found.group(1))
    return None


def venue_from_invitation(invitation):
    """Venue id of an open submission invitation.

    Parameters
    ----------
    invitation
        Invitation dict from the open-invitations listing.

    Returns
    -------
    The venue id, or ``None`` when the invitation is not a paper submission.
    """
    invitation_id = str(invitation.get("id") or "")
    if "/-/" not in invitation_id:
        return None
    venue, name = invitation_id.split("/-/", 1)
    if not re.fullmatch(r"(?:\w+_)?Submission", name) or re.search(r"Withdrawn|Desk_Reject", name):
        return None
    return invitation.get("domain") or venue


RANK_ORDER = {"A*": 0, "A": 1, "B": 2, "C": 3}
# OpenReview names some series differently from the ranking tables.
RANK_ALIASES = {"thewebconf": "www", "nips": "neurips", "acm mm": "mm"}


def load_ranked(folder=None):
    """Best rank of each series acronym in the ranking tables.

    Parameters
    ----------
    folder
        Folder of ``<SOURCE>.csv`` tables, ``data/raw/rankings`` by default.
        The latest ICORE table is read, and CORE2023 for series it lacks.

    Returns
    -------
    A dict ``{acronym in lower case: rank}`` holding ranks ``A*`` to ``C``.
    """
    folder = Path(folder) if folder else ROOT / "data" / "raw" / "rankings"
    tables = sorted(folder.glob("ICORE*.csv"), reverse=True)[:1] + sorted(folder.glob("CORE2023.csv"))
    ranked = {}
    for path in tables:
        with open(path, encoding="utf-8", errors="replace", newline="") as handle:
            for row in csv.reader(handle):
                if len(row) < 5:
                    continue
                acronym, rank = row[2].strip().lower(), row[4].strip().upper()
                if acronym and rank in RANK_ORDER and acronym not in ranked:
                    ranked[acronym] = rank
    return ranked


def venue_rank(venue_id, ranked):
    """Rank of the series a venue id belongs to, or ``None``.

    Workshops are not ranked, even those of a ranked host.

    Parameters
    ----------
    venue_id
        Venue id.
    ranked
        Dict from :func:`load_ranked`.

    Returns
    -------
    ``A*``, ``A``, ``B``, ``C`` or ``None``.
    """
    if not ranked:
        return None
    parsed = parse_venue_id(venue_id)
    if parsed["kind"] == "workshop" or parsed["parent"]:
        return None
    for name in (parsed["host"], parsed["acronym"]):
        key = (name or "").strip().lower()
        key = RANK_ALIASES.get(key, key)
        if key in ranked:
            return ranked[key]
    return None


def priority(venue_id, current_year, open_venues, ranked=None):
    """Priority tier of a venue, lower first.

    Main events of ranked series come before anything else, so that the
    flagship conferences (ICLR, NeurIPS, ICML, ...) are read in every run
    even when hundreds of workshops are open.

    Parameters
    ----------
    venue_id
        Venue id.
    current_year
        Year of the run.
    open_venues
        Venues whose submission invitation is open now.
    ranked
        Dict from :func:`load_ranked`, or ``None``.

    Returns
    -------
    ``0`` to ``3`` for main events and tracks of series ranked A* to C,
    then ``4`` for open venues, ``5`` for next year and later, ``6`` for this
    year, ``7`` for last year.
    """
    rank = venue_rank(venue_id, ranked)
    if rank is not None:
        return RANK_ORDER[rank]
    if venue_id in open_venues:
        return 4
    year = id_year(venue_id) or 0
    if year > current_year:
        return 5
    if year == current_year:
        return 6
    return 7


def order_venues(venues, today, open_venues, per_run, ranked=None):
    """Order venues by priority tier, rotating the lower tiers day by day.

    Parameters
    ----------
    venues
        Kept venue ids.
    today
        Date of the run.
    open_venues
        Venues whose submission invitation is open now.
    per_run
        About how many venues one run can fetch, the rotation step.
    ranked
        Dict from :func:`load_ranked`, or ``None``.

    Returns
    -------
    The ordered list. Inside a ranked tier, later years come first.
    """
    tiers = {}
    for venue in sorted(set(venues)):
        tiers.setdefault(priority(venue, today.year, open_venues, ranked), []).append(venue)
    ordered = []
    for tier in sorted(tiers):
        items = tiers[tier]
        if tier < 4:
            items = sorted(items, key=lambda venue: (-(id_year(venue) or 0), venue))
        elif tier > 4:
            offset = (today.toordinal() * max(1, per_run)) % len(items)
            items = items[offset:] + items[:offset]
        ordered.extend(items)
    return ordered


class Budget:
    """Request counter shared by one run.

    Parameters
    ----------
    client
        :class:`PoliteClient` whose log counts the requests.
    cap
        Most requests allowed.
    deadline
        ``time.monotonic()`` value after which no new request starts, or
        ``None`` for no time limit.
    """

    def __init__(self, client, cap, deadline=None):
        self.client = client
        self.cap = cap
        self.deadline = deadline
        self.stopped = None

    def left(self):
        """Requests still allowed."""
        return self.cap - len(self.client.log)

    def get(self, url, max_age=None):
        """Download through the client unless the run has stopped.

        Parameters
        ----------
        url
            Address.
        max_age
            Cache age accepted without a request.

        Returns
        -------
        The :class:`Response`, or ``None`` when the cap is reached or the API
        asked to slow down.
        """
        if self.stopped or self.left() <= 0:
            self.stopped = self.stopped or "request cap"
            return None
        if self.deadline is not None and time.monotonic() >= self.deadline:
            self.stopped = "time budget"
            return None
        response = self.client.get(url, max_age=max_age)
        if response.status == 429:
            # Too many requests: stop the run, never retry another way.
            self.stopped = "HTTP 429"
        return response


def load_json(response, key):
    """First item of a list in a JSON answer.

    Parameters
    ----------
    response
        :class:`Response` or ``None``.
    key
        ``groups`` or ``invitations``.

    Returns
    -------
    The first item, or ``None``.
    """
    if response is None or not response.ok:
        return None
    try:
        items = response.json().get(key) or []
    except (ValueError, AttributeError):
        return None
    return items[0] if items and isinstance(items[0], dict) else None


def invitation_url(invitation_id):
    """API address of an invitation, expired ones included.

    Parameters
    ----------
    invitation_id
        Invitation id.

    Returns
    -------
    The URL.
    """
    return f"{API}/invitations?id={urllib.parse.quote(invitation_id, safe='/~')}&expired=true"


def is_closed_long_ago(invitation, now):
    """Whether an invitation closed more than two weeks ago.

    Parameters
    ----------
    invitation
        Invitation dict.
    now
        Aware datetime of the run.

    Returns
    -------
    True when its ``expdate`` and ``duedate`` are both well in the past.
    """
    times = [invitation.get(key) for key in ("expdate", "duedate") if isinstance(invitation.get(key), (int, float))]
    if not times:
        return False
    last = datetime.fromtimestamp(max(times) / 1000, timezone.utc)
    return now - last > CLOSED_AFTER


def get_invitation(budget, invitation_id, now):
    """Download an invitation, keeping long-closed ones in cache longer.

    Parameters
    ----------
    budget
        :class:`Budget` of the run.
    invitation_id
        Invitation id.
    now
        Aware datetime of the run.

    Returns
    -------
    A tuple ``(invitation, response)``; the invitation is ``None`` when it
    does not exist or the run stopped.
    """
    url = invitation_url(invitation_id)
    before = len(budget.client.log)
    response = budget.get(url, max_age=CLOSED_MAX_AGE)
    invitation = load_json(response, "invitations")
    if response is not None and response.from_cache and len(budget.client.log) == before:
        if invitation is None or not is_closed_long_ago(invitation, now):
            response = budget.get(url)
            invitation = load_json(response, "invitations")
    return invitation, response


def discover(budget, use_open=True):
    """Venue ids to fetch and the open submission invitations.

    Parameters
    ----------
    budget
        :class:`Budget` of the run.
    use_open
        Whether to try the open-invitations listing.

    Returns
    -------
    A tuple ``(venues, open_invitations, info)``: every listed venue id, a
    dict from invitation id to invitation, and counts for the run log.
    """
    info = {"active_status": None, "active_venues": 0, "open_status": None, "open_invitations": 0}
    venues = []
    response = budget.get(ACTIVE_URL)
    info["active_status"] = response.status if response else None
    group = load_json(response, "groups")
    if group:
        venues.extend(member for member in group.get("members") or [] if isinstance(member, str))
    info["active_venues"] = len(venues)
    open_invitations = {}
    if use_open:
        response = budget.get(OPEN_URL)
        info["open_status"] = response.status if response else None
        if response is not None and response.ok:
            try:
                listed = response.json().get("invitations") or []
            except (ValueError, AttributeError):
                listed = []
            for invitation in listed:
                if not isinstance(invitation, dict):
                    continue
                venue = venue_from_invitation(invitation)
                if venue:
                    open_invitations[invitation["id"]] = invitation
                    venues.append(venue)
            info["open_invitations"] = len(open_invitations)
    return venues, open_invitations, info


def track_parent(venue_id, venues):
    """The venue that ``venue_id`` is a track of, or ``None``.

    Some workshops open one OpenReview venue per call, named after the
    workshop with a suffix:
    ``thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro`` takes full papers
    and ``.../CVPath-Vision4Neuro-Short-Papers-And-Abstracts`` short papers.
    Read alone, the second looks like an event of its own and takes the
    workshop's other dates from other sources. A venue whose id is another
    listed venue's id plus ``-<words>`` or ``_<words>`` is that venue's
    track.

    Parameters
    ----------
    venue_id
        Venue id.
    venues
        All venue ids listed in this run.

    Returns
    -------
    A tuple ``(parent_id, track)`` with the track in lower-case words, or
    ``None``.
    """
    if venue_id.rsplit("/", 1)[-1].lower() in MAIN_SUFFIXES:
        # Conference_Regular_Track is the main track, not a track of Conference.
        return None
    best = None
    for other in venues:
        if other == venue_id or len(other) >= len(venue_id) or not venue_id.startswith(other):
            continue
        rest = venue_id[len(other):]
        if rest[0] not in "-_" or "/" in rest or not re.search(r"[A-Za-z]{3}", rest):
            continue
        if best is None or len(other) > len(best):
            best = other
    if best is None or parse_venue_id(best)["year"] != parse_venue_id(venue_id)["year"]:
        return None
    track = re.sub(r"[\s_-]+", " ", venue_id[len(best):]).strip().lower()
    return best, track


def fold_tracks(records, venues):
    """Turn the records of track venues into tracks of their event.

    A record whose venue is a track of another venue (see
    :func:`track_parent`) has its milestones moved to that track. When the
    parent's record is in the same run, they join it and the track record
    goes; otherwise the track record keeps them under the parent's acronym
    and venue, so the normalizer joins them to the event.

    Parameters
    ----------
    records
        Raw records of the run.
    venues
        All venue ids listed in this run.

    Returns
    -------
    The records to write.
    """
    by_venue = {record["extra"].get("venue_id"): record for record in records}
    result = []
    for record in records:
        venue_id = record["extra"].get("venue_id")
        found = track_parent(venue_id, set(venues) | set(by_venue)) if venue_id else None
        if not found:
            result.append(record)
            continue
        parent_id, track = found
        milestones = [dict(entry, track=track if entry.get("track") in (None, "main") else
                           f"{track} {entry['track']}") for entry in record["milestones"]]
        parent = by_venue.get(parent_id)
        if parent is not None and parent is not record:
            parent["milestones"].extend(milestones)
            parent["extra"].setdefault("tracks_from", []).append(venue_id)
            continue
        parsed = parse_venue_id(parent_id)
        record["milestones"] = milestones
        record["acronym"] = parsed["acronym"] or record["acronym"]
        name = record.get("name") or ""
        cut = name.rfind(" - ")
        if cut > 0 and re.sub(r"\W+", "", name[cut + 3:]).lower().startswith(re.sub(r"\W+", "", track)[:10]):
            record["name"] = name[:cut].strip()
        record["extra"]["track_of"] = parent_id
        result.append(record)
    return result


def fetch(client, today=None, cap=REQUEST_CAP, limit=None, use_open=True, fetched_at=None, ranked=None,
          minutes=None, out_path=None):
    """Download venues and build raw records.

    Parameters
    ----------
    client
        :class:`PoliteClient`.
    today
        Date of the run, defaults to today (UTC).
    cap
        Most requests in this run.
    limit
        Most venues to process, for tests and trial runs.
    use_open
        Whether to try the open-invitations listing.
    fetched_at
        ISO time written into the records.
    ranked
        Dict from :func:`load_ranked`, read from ``data/raw/rankings`` when
        ``None``.
    minutes
        Time budget: no new request starts after this many minutes, and the
        venues read so far are kept. ``None`` for no limit.
    out_path
        Optional target JSONL path. When provided and at least one fresh record
        was read, active venues that failed or were not reached keep their
        previous record from the last snapshot.

    Returns
    -------
    A tuple ``(records, log)``. ``log`` holds counts for the run log and
    ``reachable``, False when the API gave no venue list at all.
    """
    today = today or datetime.now(timezone.utc).date()
    now = datetime(today.year, today.month, today.day, 12, tzinfo=timezone.utc)
    fetched_at = fetched_at or now_iso()
    deadline = time.monotonic() + 60 * minutes if minutes else None
    budget = Budget(client, cap, deadline)
    listed, open_invitations, info = discover(budget, use_open)
    log = dict(info)
    log["skipped"] = {}
    kept = []
    for venue in dict.fromkeys(listed):
        reason = skip_reason(venue, today.year)
        if reason:
            log["skipped"][reason] = log["skipped"].get(reason, 0) + 1
        else:
            kept.append(venue)
    open_venues = {venue_from_invitation(invitation) for invitation in open_invitations.values()}
    ranked = load_ranked() if ranked is None else ranked
    ordered = order_venues(kept, today, open_venues, cap // 2, ranked)
    log["ranked_venues"] = sum(1 for venue in kept if venue_rank(venue, ranked))
    if limit is not None:
        ordered = ordered[:limit]
    log.update({"kept": len(kept), "processed": 0, "no_group": 0, "no_invitation": 0})
    records = []
    for venue in ordered:
        if budget.stopped or budget.left() <= 0:
            budget.stopped = budget.stopped or "request cap"
            break
        if budget.deadline is not None and time.monotonic() >= budget.deadline:
            budget.stopped = "time budget"
            break
        response = budget.get(f"{API}/groups?id={urllib.parse.quote(venue, safe='/~')}", max_age=GROUP_MAX_AGE)
        group = load_json(response, "groups")
        if response is None:
            break
        log["processed"] += 1
        if group is None:
            log["no_group"] += 1
            continue
        content = group.get("content") or {}
        submission_id = content_value(content, "submission_id") or f"{venue}/-/Submission"
        invitation = open_invitations.get(submission_id)
        if invitation is None:
            invitation, _ = get_invitation(budget, submission_id, now)
        full_invitation = None
        full_id = content_value(content, "full_submission_invitation_id")
        if invitation is not None and full_id:
            full_invitation = open_invitations.get(full_id)
            if full_invitation is None:
                full_invitation, _ = get_invitation(budget, full_id, now)
        if invitation is None:
            log["no_invitation"] += 1
        records.append(build_record(venue, group, invitation, full_invitation, fetched_at,
                                    open_now=submission_id in open_invitations))
    records = fold_tracks(records, listed)
    if out_path is not None and records:
        records, carried = merge_with_previous(records, out_path, keep_ids=set(kept))
        log["carried_forward"] = carried
    log["records"] = len(records)
    log["stopped"] = budget.stopped
    log["requests"] = len(client.log)
    log["status"] = client.summary()
    log["reachable"] = bool(info["active_venues"] or info["open_invitations"])
    return records, log


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code: 0 when the API answered, 1 when it gave no venue list.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser = commands.add_parser("fetch", help="download venues and write today's JSONL")
    fetch_parser.add_argument("--limit", type=int, default=None, help="most venues to process")
    fetch_parser.add_argument("--cap", type=int, default=REQUEST_CAP, help="most requests in this run")
    fetch_parser.add_argument("--min-delay", type=float, default=MIN_DELAY, help="seconds between requests")
    fetch_parser.add_argument("--no-open", action="store_true", help="skip the open-invitations listing")
    fetch_parser.add_argument("--time-budget", type=float, default=TIME_BUDGET_MINUTES,
                              help="minutes after which no new request starts, venues read are kept")
    args = parser.parse_args(argv)
    client = PoliteClient(min_delay=args.min_delay)
    today = datetime.now(timezone.utc).date()
    path = OUT_DIR / f"{today.isoformat()}.jsonl"
    records, log = fetch(
        client,
        today=today,
        cap=args.cap,
        limit=args.limit,
        use_open=not args.no_open,
        minutes=args.time_budget,
        out_path=path if args.limit is None else None,
    )
    print(json.dumps(log, sort_keys=True, default=str))
    if not log["reachable"]:
        print(f"OpenReview gave no venue list (active_venues HTTP {log['active_status']}, "
              f"open invitations HTTP {log['open_status']})", file=sys.stderr)
        return 1
    problem = snapshot_check(records, path) if args.limit is None else None
    if problem:
        # A run cut short by errors keeps the earlier files as they are.
        print(f"OpenReview: not written, {problem}", file=sys.stderr)
        return 1
    target = write_jsonl(records, path)
    print(f"{len(records)} records -> {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
