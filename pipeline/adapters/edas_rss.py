"""Convert the EDAS "conferences accepting submissions" RSS feed to raw records.

The feed is ``https://edas.info/rssConferences.php``. EDAS refuses GitHub's
runners, so nothing here downloads it: a copy saved from a browser is put in
``data/inbox/edas/`` under any name. ``--inbox`` keeps each readable copy as
``data/raw/edas/rss/<YYYY-MM-DD>.xml`` (the day it was taken in) and removes
it from the inbox; a file that holds no conference stays there untouched.
Each kept file becomes ``data/raw/edas/<YYYY-MM-DD>.jsonl`` in the raw record
format of ``docs/DATA_MODEL.md``. Running it again over all kept files applies
parser fixes to past copies too. With no copy at all the other sources carry
the data and nothing here changes.

The feed only carries a short title, a link and one sentence of description,
so most fields of the raw format stay ``null``. Nothing is invented: the
normalization step sends what is missing to the review queue.

Usage::

    python -m pipeline.adapters.edas_rss data/raw/edas/rss/2026-12-15.xml
    python -m pipeline.adapters.edas_rss --all
    python -m pipeline.adapters.edas_rss --inbox --all
"""

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ElementTree
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from pipeline.adapters.http import write_atomic

ROOT = Path(__file__).resolve().parents[2]
RSS_DIR = ROOT / "data" / "raw" / "edas" / "rss"
OUT_DIR = ROOT / "data" / "raw" / "edas"
INBOX = ROOT / "data" / "inbox" / "edas"
FEED_URL = "https://edas.info/rssConferences.php"
SCHEMA_ID = "cfp.raw/1"

MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE_TEXT = rf"{MONTH}\.?\s+\d{{1,2}}(?:\s*[-–]\s*(?:{MONTH}\.?\s+)?\d{{1,2}})?(?:,?\s*\d{{4}})?"
# Dates as EDAS writes them after the place: "December 20-22, 2026",
# "June 30 - July 2, 2027", "28-30 July 2027" or "31 May - 4 June 2027".
WHEN_TEXT = (
    rf"(?:{MONTH}\.?\s+\d{{1,2}}(?:\s*[-–]\s*(?:{MONTH}\.?\s+)?\d{{1,2}})?(?:,?\s*\d{{4}})?"
    rf"|\d{{1,2}}(?:\s*[-–]\s*\d{{1,2}})?\s+{MONTH}\.?(?:\s*[-–]\s*\d{{1,2}}\s+{MONTH}\.?)?,?\s+\d{{4}})"
)
TAKES_PLACE_RE = re.compile(r"^(?P<name>.*?)\s+takes place\s+(?:in|at)\s+(?P<rest>.*)$", re.I | re.S)
PLACE_WHEN_RE = re.compile(rf"^(?P<place>.*?)[\s,]*(?:\bfrom\s+|\bon\s+)?(?P<when>{WHEN_TEXT})\s*\.?\s*$", re.I | re.S)
# Sentences that follow the first one in every EDAS description.
SENTENCE_STARTS = r"(?:Papers can be registered|The track registrations|The conference home page|Submissions? (?:are|is) due)"
REGISTER_RE = re.compile(rf"Papers can be registered until\s+(?P<date>{DATE_TEXT})", re.I)
TRACKS_RE = re.compile(rf"track registrations close between\s+(?P<first>{DATE_TEXT})\s+and\s+(?P<last>{DATE_TEXT})", re.I)
HOMEPAGE_RE = re.compile(r"home page is at\s+(?P<url>https?://\S+?)(?:[.,;)]?\s|[.,;)]?$)", re.I)
DEADLINE_RE = re.compile(
    rf"(?P<label>[A-Za-z][A-Za-z -]{{2,40}}?)\s+(?:is|are)\s+due\s+(?:on\s+|by\s+)?(?P<date>{DATE_TEXT}(?:\s+\d{{1,2}}:\d{{2}})?(?:\s*\(?[A-Za-z]{{2,5}}(?:[+-]\d{{1,2}})?\)?)?)",
    re.I,
)
TITLE_RE = re.compile(
    r"^(?P<prefix>Non-IEEE\s+)?(?:(?P<lead>(?:19|20)\d\d)[\s-]+)?(?P<acronym>.+?)"
    r"(?:[\s'’-]*(?P<yyyy>(?:19|20)\d\d)|(?<=[A-Za-z\s'’-])['’\s-]?(?P<yy>[2-4]\d))?\s*$"
)
UNKNOWN_PLACES = {"unknown", "tbd", "tba", "n/a"}

def text_of(item, tag):
    """Text of a child element, unescaped and stripped.

    Parameters
    ----------
    item
        RSS ``item`` element.
    tag
        Child tag name.

    Returns
    -------
    The text, or ``None`` when the child is missing or empty.
    """
    node = item.find(tag)
    if node is None or node.text is None:
        return None
    value = html.unescape(node.text).strip()
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value or None


def parse_title(title):
    """Acronym and year from an EDAS listing title.

    Parameters
    ----------
    title
        Title such as ``ACICST 2027``, ``Non-IEEE IWSC'27`` or ``BEAD-MD-CP2027``.

    Returns
    -------
    A tuple ``(acronym, year, non_ieee)``. ``year`` is ``None`` when the title
    has none.
    """
    if not title:
        return None, None, False
    match = TITLE_RE.match(title.strip())
    if not match:
        return title.strip(), None, False
    acronym = match.group("acronym").strip(" -")
    # "20th IEEE MCSoC-2027": the edition number is not part of the acronym.
    acronym = re.sub(r"^\d{1,3}(?:st|nd|rd|th)\s+", "", acronym, flags=re.I) or acronym
    year = None
    if match.group("yyyy"):
        year = int(match.group("yyyy"))
    elif match.group("lead"):
        year = int(match.group("lead"))
    elif match.group("yy"):
        year = 2000 + int(match.group("yy"))
    else:
        inside = re.search(r"(?<!\d)((?:19|20)\d\d)(?!\d)", title)
        if inside:
            year = int(inside.group(1))
    return acronym, year, bool(match.group("prefix"))


def deadline(milestone_type, label, at, track="main"):
    """Build one raw milestone.

    Parameters
    ----------
    milestone_type
        Milestone type from the data model, such as ``submission``.
    label
        Words for the deadline as EDAS gives them.
    at
        Date text.
    track
        Track the deadline belongs to.

    Returns
    -------
    A raw milestone dict.
    """
    return {"type": milestone_type, "label": label, "track": track, "at": at.strip(),
            "timezone": None, "status": None, "previous": []}


def placeholder_date(at, today=None):
    """Whether a deadline is a far-future placeholder, such as EDAS' Dec 31, 2037.

    Parameters
    ----------
    at
        Date text.
    today
        Current date, defaults to the UTC date.

    Returns
    -------
    True when the text names a year more than five years ahead.
    """
    today = today or datetime.now(timezone.utc).date()
    years = [int(year) for year in re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", at or "")]
    return any(year > today.year + 5 for year in years)


REGISTRATION_OPEN_DAYS = 14  # registration still open this close to the event is not a paper deadline
MONTH_NUMBERS = {name: number for number, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def first_day(text):
    """First ``Month day ... year`` date in a date text, or ``None``.

    ``December 20-22, 2026`` and ``20-22 December 2026`` give 2026-12-20.
    A text without a year gives ``None``.
    """
    text = str(text or "")
    years = re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", text)
    month_first = re.search(r"\b([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?!\d)", text)
    day_first = re.search(r"(?<!\d)(\d{1,2})\s+([A-Za-z]{3})[a-z]*\b", text)
    found = []
    if month_first and month_first.group(1).lower() in MONTH_NUMBERS:
        found.append((month_first.start(), month_first.group(1), month_first.group(2)))
    if day_first and day_first.group(2).lower() in MONTH_NUMBERS:
        found.append((day_first.start(), day_first.group(2), day_first.group(1)))
    if not found or not years:
        return None
    _, month, day = min(found)
    try:
        return datetime(int(years[-1]), MONTH_NUMBERS[month.lower()], int(day)).date()
    except ValueError:
        return None


def registration_type(at, when, milestones):
    """Milestone type of EDAS' "Papers can be registered until" date.

    Registering a paper in EDAS (title, authors, abstract) comes before the
    full paper when the item names another submission deadline, so it is an
    abstract deadline then. Alone, it is the paper deadline, as for most
    conferences that EDAS hosts, unless it falls within
    :data:`REGISTRATION_OPEN_DAYS` days of the event or after its start: such
    a date only says how long EDAS stays open, and is kept as ``other``.

    Parameters
    ----------
    at
        The registration date text.
    when
        The event's date text, or ``None``.
    milestones
        The item's other deadlines.

    Returns
    -------
    ``abstract``, ``submission`` or ``other``.
    """
    if any(item.get("type") == "submission" for item in milestones):
        return "abstract"
    deadline_day, start = first_day(at), first_day(when)
    if deadline_day and start and (start - deadline_day).days <= REGISTRATION_OPEN_DAYS:
        return "other"
    return "submission"


def parse_description(description):
    """Read name, place, dates, deadlines and home page from a description.

    Parameters
    ----------
    description
        Description text. EDAS writes ``<name> takes place in <place> <dates>.``
        then ``Papers can be registered until <date>.`` or ``The track
        registrations close between <date> and <date>.``, then ``The
        conference home page is at <url>``.

    Returns
    -------
    A dict with ``name``, ``location``, ``when``, ``homepage`` and
    ``milestones``. Missing parts are ``None`` or empty.
    """
    result = {"name": None, "location": None, "when": None, "homepage": None, "milestones": []}
    if not description:
        return result
    text = re.sub(r"\s+", " ", description).strip()
    parts = re.split(rf"\.?\s+(?={SENTENCE_STARTS})", text, maxsplit=1)
    first_sentence = parts[0]
    rest = parts[1] if len(parts) > 1 else ""
    match = TAKES_PLACE_RE.match(first_sentence)
    if match:
        result["name"] = match.group("name").strip(" .") or None
        place_when = match.group("rest").strip()
        timed = PLACE_WHEN_RE.match(place_when)
        if timed:
            place = timed.group("place").strip(" .,")
            result["when"] = timed.group("when").strip(" .") or None
        else:
            place = place_when.strip(" .,")
        result["location"] = None if place.lower() in UNKNOWN_PLACES else (place or None)
    else:
        result["name"] = first_sentence.strip(" .") or None
    registered = REGISTER_RE.search(rest)
    tracks = TRACKS_RE.search(rest)
    if tracks:
        result["milestones"].append(deadline("submission", "First track registration closes", tracks.group("first"), "earliest track"))
        result["milestones"].append(deadline("submission", "Last track registration closes", tracks.group("last"), "latest track"))
    for other in DEADLINE_RE.finditer(rest):
        result["milestones"].append(deadline(None, other.group("label").strip(), other.group("date")))
    if registered:
        kind = registration_type(registered.group("date"), result.get("when"), result["milestones"])
        result["milestones"].insert(0, deadline(kind, "Papers can be registered until", registered.group("date")))
    result["milestones"] = [item for item in result["milestones"] if not placeholder_date(item["at"])]
    homepage = HOMEPAGE_RE.search(rest + " ")
    if homepage:
        result["homepage"] = homepage.group("url")
    return result

def year_hint(when, published):
    """Add a year to a date range that has none, from the item's own data.

    EDAS descriptions often write ``June 15-18`` without a year. The year is
    taken from the title when it has one, which the caller does first. Here
    the publication date is used only to say that the event is not earlier
    than the listing.

    Parameters
    ----------
    when
        Date text without a year.
    published
        Publication date of the item, or ``None``.

    Returns
    -------
    The year as an int, or ``None``.
    """
    if not when or not published:
        return None
    return published.year


JOURNAL_RE = re.compile(r"\bjournals?\b|\btransactions\b|\bspecial\s+issues?\b", re.I)
JOURNAL_URL_RE = re.compile(r"^https?://journals?\.|/journals?/", re.I)


def is_journal(name, title, homepage):
    """Whether an EDAS entry is a journal or a journal special issue.

    Parameters
    ----------
    name, title
        Full name and short title of the entry.
    homepage
        Its home page, or ``None``.

    Returns
    -------
    True for ``Inter Journal of Computing and Digital Systems``, ``SN
    Computer Science Journal by SPRINGER SPECIAL ISSUES`` or a home page on
    a journal site, unless the name says it is a conference.
    """
    text = f"{name or ''} {title or ''}"
    if re.search(r"\b(?:conference|symposium|workshop|congress|summit|forum)\b", text, re.I):
        return False
    return bool(JOURNAL_RE.search(text) or JOURNAL_URL_RE.search(homepage or ""))


def convert(xml_text, fetched_at):
    """Convert one RSS download into raw records.

    Parameters
    ----------
    xml_text
        RSS document.
    fetched_at
        ISO time of the download, written into every record.

    Returns
    -------
    A list of raw record dicts in the ``cfp.raw/1`` format.
    """
    root = ElementTree.fromstring(xml_text)
    # The feed is RSS 1.0 (RDF) with namespaced tags. Drop the namespaces so
    # RSS 2.0 and RSS 1.0 documents read the same way.
    for element in root.iter():
        if isinstance(element.tag, str) and "}" in element.tag:
            element.tag = element.tag.split("}", 1)[1]
    records = []
    for item in root.iter("item"):
        original = {child.tag: (child.text or "").strip() for child in item}
        about = next((value for key, value in item.attrib.items() if key.rsplit("}", 1)[-1] == "about"), None)
        if about:
            original["about"] = about
        title = text_of(item, "title")
        link = text_of(item, "link")
        description = text_of(item, "description")
        guid = text_of(item, "guid") or original.get("about")
        published = None
        if text_of(item, "pubDate"):
            try:
                published = parsedate_to_datetime(text_of(item, "pubDate"))
            except (TypeError, ValueError):
                published = None
        elif text_of(item, "date"):
            try:
                published = datetime.fromisoformat(text_of(item, "date").replace("Z", "+00:00"))
            except ValueError:
                published = None
        conference_id = None
        for candidate in (link, guid):
            match = re.search(r"[?&]c=(\d+)", candidate or "")
            if match:
                conference_id = match.group(1)
                break
        acronym, year, non_ieee = parse_title(title)
        parsed = parse_description(description)
        when = parsed["when"]
        if when and not re.search(r"(19|20)\d\d", when):
            hint = year or year_hint(when, published)
            when = f"{when}, {hint}" if hint else when
        if is_journal(parsed["name"], title, parsed["homepage"] or original.get("about")):
            # EDAS also takes papers for journals and their special issues,
            # which have no event: they are not conference editions.
            continue
        kind = None
        if re.search(r"workshops?\b", f"{parsed['name'] or ''} {title or ''}", re.I):
            kind = "workshop"
        records.append({
            "schema": SCHEMA_ID,
            "source": "edas",
            "source_id": conference_id or guid or link or title,
            "fetched_at": fetched_at,
            "source_url": link,
            "title": title,
            "acronym": acronym,
            "year": year,
            "name": parsed["name"],
            "kind": kind,
            "parent": None,
            "location": parsed["location"],
            "city": None,
            "country": None,
            "start": None,
            "end": None,
            "when": when,
            "homepage": parsed["homepage"] or original.get("about"),
            "milestones": parsed["milestones"],
            "topics": [],
            "publisher": None,
            "sponsors": [],
            "proceedings": [],
            "extra": {"non_ieee": non_ieee, "published": published.isoformat() if published else None},
            "original": original,
        })
    return records


def fetched_at_for(path):
    """Download time for a kept RSS file, from its name.

    Parameters
    ----------
    path
        Path named ``<YYYY-MM-DD>.xml``.

    Returns
    -------
    ISO time at midnight UTC of that day.
    """
    day = datetime.strptime(path.stem[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return day.isoformat().replace("+00:00", "Z")


def convert_file(path, out_dir=OUT_DIR):
    """Convert one kept RSS file and write its JSONL next to it.

    Parameters
    ----------
    path
        Path to ``data/raw/edas/rss/<YYYY-MM-DD>.xml``.
    out_dir
        Folder for the JSONL output.

    Returns
    -------
    The path of the JSONL file written.
    """
    path = Path(path)
    records = convert(path.read_text(encoding="utf-8"), fetched_at_for(path))
    out_dir = Path(out_dir)
    target = out_dir / f"{path.stem[:10]}.jsonl"
    # Replaced in one step, so a stopped run never leaves half a file.
    write_atomic(target, "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                                 for record in records))
    return target


def take_inbox(inbox=INBOX, rss_dir=RSS_DIR, today=None):
    """Keep the feeds saved by hand in the inbox.

    Each file that holds at least one conference is moved to
    ``<rss_dir>/<today>.xml``; of several files the last by name wins, and a
    copy kept earlier the same day is replaced. A file that cannot be read or
    holds no conference stays in the inbox and is reported, so a wrong upload
    never replaces a good copy.

    Parameters
    ----------
    inbox
        Folder of the files saved by hand.
    rss_dir
        Folder of the kept feeds.
    today
        Day to name the kept copy after, defaults to today (UTC).

    Returns
    -------
    ``(kept, skipped)``: the path written, or ``None``, and the names of the
    files left in the inbox.
    """
    inbox, rss_dir = Path(inbox), Path(rss_dir)
    day = (today or datetime.now(timezone.utc).date()).isoformat()
    fetched_at = f"{day}T00:00:00Z"
    kept, skipped = None, []
    names = sorted(p for p in inbox.glob("*") if p.is_file() and not p.name.startswith(".")
                   and p.name.lower() != "readme.md")
    for path in names:
        try:
            text = path.read_text(encoding="utf-8")
            count = len(convert(text, fetched_at))
        except (OSError, UnicodeDecodeError, ElementTree.ParseError, ValueError) as error:
            print(f"{path.name}: not an EDAS feed ({error.__class__.__name__}), left in the inbox",
                  file=sys.stderr)
            skipped.append(path.name)
            continue
        if not count:
            print(f"{path.name}: holds no conference, left in the inbox", file=sys.stderr)
            skipped.append(path.name)
            continue
        rss_dir.mkdir(parents=True, exist_ok=True)
        kept = rss_dir / f"{day}.xml"
        write_atomic(kept, text)
        path.unlink()
        print(f"{path.name}: {count} conferences -> {kept.name}")
    return kept, skipped


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="*", help="RSS files to convert")
    parser.add_argument("--all", action="store_true", help="convert every file in data/raw/edas/rss")
    parser.add_argument("--inbox", action="store_true",
                        help="first keep the feeds saved by hand in data/inbox/edas")
    args = parser.parse_args(argv)
    files = [Path(name) for name in args.files]
    if args.inbox:
        kept, _ = take_inbox()
        if kept and not args.all:
            files.append(kept)
    if args.all:
        files = sorted(RSS_DIR.glob("*.xml"))
    if not files:
        print("no RSS files to convert", file=sys.stderr)
        return 0
    for path in files:
        target = convert_file(path)
        count = sum(1 for _ in open(target, encoding="utf-8"))
        print(f"{path.name}: {count} records -> {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
