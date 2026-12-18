"""Read important dates, event dates and place from conference homepages.

Source name ``official``. The adapter does two jobs and writes their raw
records to ``data/raw/official/<YYYY-MM-DD>.jsonl``:

A. Fill gaps of published editions. It reads ``data/public/editions/*.json``
   and picks editions that are upcoming (or have no start date), have a
   homepage that is not a submission system or aggregator, and miss
   something: no main submission deadline, no start/end, no country, or only
   tentative or time-assumed deadlines. It downloads the homepage and, when the
   homepage shows no important dates, at most two links of the same site whose
   text or address suggests dates or a call for papers.

B. Cover conferences held in Vietnam. ``pipeline/adapters/config/
   vietnam_series.yaml`` lists recurring series verified by hand. For each
   series the edition page of the current and the next year (or its stable
   homepage) is downloaded and, when it answers 200 and mentions that year, a
   record ``<slug>-<year>`` is written with ``country`` "Vietnam".

C. Cover well-known series. ``pipeline/adapters/config/reference_series.yaml``
   lists the well-known and long-running conferences and workshops of each
   field (see :mod:`pipeline.coverage`). Every series there with an official
   address and no unfinished edition in ``data/public`` is read like a
   Vietnam series, without assuming a country, so a series that the deadline
   lists and aggregators miss still gets its next edition.

D. Find the next edition of every series seen before. ``data/state/
   series.json`` (written by the normalizer, see
   :mod:`pipeline.normalize.series_state`) lists every series any source
   has ever given. For each series whose newest edition is older than the
   year wanted, the edition address with the next year
   (``https://iccais.info/{year}``) or the series' homepage without a year
   is read, and a record is kept only when the page names the series and
   that year. Series not seen for more than three years are left out.

Pages are parsed with :mod:`html.parser` only. The parser is precise rather
than greedy: a date is kept only when a recognised label (submission,
abstract, notification, camera-ready, registration, conference dates, in
English or Vietnamese) stands on the same row or right next to it, inside an
"Important dates" block or on a ``label: date`` line. Struck-through dates
(``<del>``, ``<s>``, ``<strike>``, ``line-through``) and dates written as
"extended from" go into ``previous``. Event dates and place are taken only
when the page states them next to the event title, on a labelled line
(``Conference dates:``, ``Venue:``) or in a sentence such as "<event> will be
held at <place>" ending with a country name. Dates stay as the page writes
them; the normalizer parses them.

Every download goes through :class:`pipeline.adapters.http.PoliteClient`
(robots.txt, at least 3 s between two requests to one host, one request at
a time per host, cache of 6 days). Up to 48 sites are read at the same time,
and a run stops starting requests after its time budget (8 minutes by
default) and keeps what it finished. A page that fails is logged with its
status code and not retried another way.

Usage::

    python -m pipeline.adapters.official_pages fetch [--limit N] [--max-requests 200]
        [--workers 48] [--time-budget 8]
"""

import argparse
import json
import re
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

import yaml

from pipeline.adapters import milestone_order
from pipeline.adapters.http import PoliteClient, milestone, now_iso, raw_record, write_atomic, write_jsonl
from pipeline.normalize import dates as date_parser
from pipeline.normalize.country import build_country_index
from pipeline.normalize.text import fold, host_of, is_news_line, names_other_year, url_years

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "official"
OUT_DIR = ROOT / "data" / "raw" / SOURCE
EDITIONS_DIR = ROOT / "data" / "public" / "editions"
# Websites found by a search for editions no source links (homepage_search.py).
FOUND_FILE = ROOT / "data" / "raw" / "official" / "found_homepages.json"
SERIES_FILE = Path(__file__).resolve().parent / "config" / "vietnam_series.yaml"
REFERENCE_FILE = Path(__file__).resolve().parent / "config" / "reference_series.yaml"
SOCIAL_FILE = Path(__file__).resolve().parent / "config" / "social_series.yaml"
REFERENCE_FILES = (REFERENCE_FILE, SOCIAL_FILE)
SERIES_LIST = ROOT / "data" / "state" / "series.json"
DORMANT_YEARS = 3  # a series with no edition for longer is not looked for
COUNTRY_ALIASES = ROOT / "data" / "taxonomy" / "country_aliases.yaml"
DEFAULT_MAX_REQUESTS = 200
DEFAULT_WORKERS = 48  # sites read at the same time, one request at a time per host
DEFAULT_MINUTES = 8.0  # time budget of a run; sites read by then are kept
REFERENCE_SHARE = 0.6  # part of the request cap for the Vietnam and reference series
MAX_FOLLOW = 2
# Only the start of a very large page is parsed (the GSETS page is 16 MB).
MAX_PARSE_CHARS = 3_000_000

# Hosts of submission systems and aggregators. Their pages are read by their
# own adapters, not here. General hosting (sites.google.com, github.io,
# attend.ieee.org) is kept: many conferences have their homepage there.
SUBMISSION_HOSTS = (
    "edas.info", "easychair.org", "openreview.net", "wikicfp.com", "cmt3.research.microsoft.com",
    "softconf.com", "conftool.net", "conftool.org", "conftool.com", "linklings.net",
    "precisionconference.com", "openconf.org", "myreview.lri.fr", "confmaster.net",
    "editorialmanager.com", "manuscriptcentral.com", "papercept.net", "hotcrp.com",
    "conference-service.com", "myhuiban.com", "conferenceindex.org", "10times.com",
    "events.vtools.ieee.org", "researchgate.net", "linkedin.com", "facebook.com",
)

MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
         r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
ORD = r"(?:st|nd|rd|th)?"
YEAR = r"(?:19|20)\d\d"
DAY = r"\d{1,2}" + ORD
# Between a month and its day: a space, or nothing after an abbreviation's
# dot ("Nov.22-25, 2026", "Oct.31st, 2026").
MSP = r"(?:\s+|(?<=\.))"
# One calendar date as pages write it, always with a year. A date without a
# year is ignored on purpose: it cannot be placed safely.
DATE_TEXT = (
    rf"(?:{MONTH}{MSP}{DAY},?\s+{YEAR}"
    rf"|{DAY}\s+(?:of\s+)?{MONTH},?\s+{YEAR}"
    rf"|{YEAR}-\d{{1,2}}-\d{{1,2}}"
    rf"|\d{{1,2}}([/.-])\d{{1,2}}\1{YEAR}"
    rf"|(?:ngày\s+)?\d{{1,2}}\s+tháng\s+\d{{1,2}}\s*(?:,|năm)\s*{YEAR})"
)
DATE_RE = re.compile(rf"(?<![\w/.-]){DATE_TEXT}(?![\w/])", re.I)
DASH = r"\s*[-–—~]\s*|\s+to\s+|\s+đến\s+"
# A range of event days: "July 16-17, 2027", "13 - 15 April 2027", "15 -17, October, 2026",
# "June 30 - July 2, 2027", "2027, April 13-15", "13-15/04/2027",
# "ngày 7 - 8 tháng 11 năm 2026".
WHEN_TEXT = (
    rf"(?:{MONTH}{MSP}{DAY}(?:{DASH})(?:{MONTH}{MSP})?{DAY},?\s+{YEAR}"
    rf"|{DAY}(?:\s+{MONTH})?(?:{DASH}){DAY},?\s+{MONTH},?\s+{YEAR}"
    rf"|{YEAR},?\s+{MONTH}{MSP}{DAY}(?:{DASH})(?:{MONTH}{MSP})?{DAY}"
    rf"|\d{{1,2}}(?:{DASH})\d{{1,2}}[/.]\d{{1,2}}[/.]{YEAR}"
    rf"|\d{{1,2}}[/.]\d{{1,2}}(?:{DASH})\d{{1,2}}[/.]\d{{1,2}}[/.]{YEAR}"
    rf"|(?:ngày\s+)?\d{{1,2}}(?:{DASH})\d{{1,2}}\s+tháng\s+\d{{1,2}}\s*(?:,|năm)\s*{YEAR})"
)
WHEN_RE = re.compile(rf"(?<![\w/.-]){WHEN_TEXT}(?![\w/])", re.I)
TIME_ZONE_RE = re.compile(
    r"^\s*(?:,|at|@)?\s*(?P<time>\d{1,2}[:.h]\d{2}\s*(?:[ap]\.?m\.?)?)?\s*\(?\s*"
    r"(?P<tz>AoE|anywhere\s+on\s+earth|(?:UTC|GMT)\s*[+\-−–]\s*\d{1,2}(?::?\d{2})?h?|UTC|GMT"
    r"|PST|PDT|EST|EDT|CET|CEST|ICT|JST|KST|BST)?\s*\)?",
    re.I,
)
ZONE_IN_TEXT_RE = re.compile(r"\b(AoE|anywhere\s+on\s+earth|(?:UTC|GMT)\s*[+\-−–]\s*\d{1,2}(?::?\d{2})?)h?\b", re.I)

# Heading of an important dates block.
SECTION_RE = re.compile(
    r"^\W*(?:important\s+dates?|key\s+dates|important\s+deadlines|deadlines|dates\s+(?:and|&)\s+deadlines"
    r"|submission\s+deadlines|các\s+mốc\s+thời\s+gian(?:\s+quan\s+trọng)?|thời\s+hạn(?:\s+quan\s+trọng)?"
    r"|thời\s+gian\s+quan\s+trọng|ngày\s+quan\s+trọng|hạn\s+chót)\b(?P<rest>.{0,40})$",
    re.I,
)
SECTION_LINES = 30
# Labels of the event's own dates.
CONFERENCE_LABEL_RE = re.compile(
    r"^\W*(?:conference\s+dates?|dates?\s+of\s+(?:the\s+)?conference|conference\s+days?|event\s+dates?"
    r"|ngày\s+diễn\s+ra(?:\s+hội\s+(?:nghị|thảo))?|ngày\s+tổ\s+chức(?:\s+hội\s+(?:nghị|thảo))?"
    r"|thời\s+gian\s+(?:tổ\s+chức|diễn\s+ra)(?:\s+hội\s+(?:nghị|thảo))?)\W*$",
    re.I,
)
CONFERENCE_SHORT_RE = re.compile(
    r"^\W*(?:conference|main\s+conference|conference\s+event|event|hội\s+nghị|hội\s+thảo)\W*$", re.I)
VENUE_RE = re.compile(
    r"^\W*(?:conference\s+)?(?:venue|location|place|địa\s+điểm(?:\s+tổ\s+chức)?)s?\b\s*[:：]?\s*(?P<rest>.*)$",
    re.I,
)
# "This year NeurIPS will be held in Sydney, Atlanta, and Paris.": the list
# after "held in" names the sites of an edition held in several places.
HELD_LIST_RE = re.compile(
    r"\b(?:will\s+be\s+held|is\s+held|be\s+held|will\s+take\s+place|takes\s+place|take\s+place)\b[^.;!?]*?"
    r"\b(?:in|at)\s+(?P<list>[^.;!?]+)", re.I)
SITE_ROLE_RE = re.compile(r"\(\s*(?P<role>main|satellite|hub|primary)(?:\s+(?:site|venue|location|event))?\s*\)", re.I)
# Words of a building or a campus, not of a city.
NOT_SITE_RE = re.compile(r"\b(?:university|universit[éàa]|college|institute|campus|hotel|resort|hall|cent(?:er|re)|"
                         r"convention|building|island|village|palace|museum|room)\b", re.I)
# Version of the rules that read sites from a page. The normalizer trusts a
# site list without roles only from this version on (see venues.py).
SITES_RULE = 2
# Version of the rules that read a page (dates, places, deadlines). Raise it
# whenever those rules change: every held edition of this year or later whose
# record was read under an older version is read once more, so the new rules
# reach records that would otherwise never be read again.
PAGE_RULES = 1
SITE_NAME_RE = re.compile(r"^[A-Z][\w.'’-]*(?:\s+[A-Z][\w.'’-]*){0,3}$")
HELD_RE = re.compile(
    r"\b(?:will\s+be\s+held|is\s+held|be\s+held|will\s+take\s+place|takes\s+place|take\s+place|will\s+be\s+organi[sz]ed"
    r"|is\s+organi[sz]ed|được\s+tổ\s+chức|diễn\s+ra)\b[^.;]*?\b(?:in|at|tại)\s+(?P<place>[^.;!?]+)",
    re.I,
)
# A sentence that says when the event happens: "FAIR'2026 will be held ...
# on October 8-9, 2026", "Hội thảo ... được tổ chức tại Hà Nội vào các ngày
# 7 - 8 tháng 11 năm 2026".
HELD_WHEN_RE = re.compile(
    r"\b(?:will\s+be\s+held|is\s+held|be\s+held|will\s+take\s+place|takes\s+place|take\s+place|will\s+run"
    r"|join\s+us|tổ\s+chức|diễn\s+ra)\b", re.I)
EVENT_WORD_RE = re.compile(r"conference|symposium|workshop|congress|meeting|forum|summit|hội\s+(?:nghị|thảo)", re.I)
# Clock times next to event dates: "08h00 - 17h00 (15 -17, October, 2026)".
CLOCK_RE = re.compile(r"\b\d{1,2}(?:[:.h]\d{2})\s*(?:[ap]\.?m\.?)?(?:\s*[-–—]\s*\d{1,2}(?:[:.h]\d{2})\s*(?:[ap]\.?m\.?)?)?",
                      re.I)
EXTEND_RE = re.compile(r"extend|postpone|new\s+deadline|firm|moved|deferred|gia\s+hạn|→|->", re.I)
PREVIOUS_BEFORE_RE = re.compile(r"(?:from|was|originally|old|previously|trước\s+đây)\s*[:(]?\s*$", re.I)
CURRENT_BEFORE_RE = re.compile(r"(?:extended\s+to|postponed\s+to|moved\s+to|to|until|now|gia\s+hạn\s+(?:đến|tới))\s*[:(]?\s*$", re.I)
# A day and month without a year right after a full date (see _follower).
FOLLOWER_RE = re.compile(
    rf"^\s*(?:→|->|/|,|;|\bthen\b)?\s*(?P<day>{DAY}\s+(?:of\s+)?{MONTH}|{MONTH}\s+{DAY})(?![\w/])(?!,?\s+{YEAR})",
    re.I)
FOLLOWER_DAYS = 120
LABELLED_LINE_RE = re.compile(r"^[\s+\-•*–·►▪◦>]*(?P<label>[^:：\d|]{3,80}?)\s*[:：–-]\s*$")
# Words that show a sentence or a heading, not a place.
NOT_PLACE_RE = re.compile(
    r"\b(?:will|held|take|takes|place|organi[sz]ed|conference|symposium|welcome|copyright|rights|reserved"
    r"|email|e-mail|phone|tel|fax|contact|deadline|submission|tổ\s+chức|hội\s+nghị|hội\s+thảo)\b",
    re.I,
)
BULLETS = " \t|:：-–—•*+·►▪◦>()[]"

# Words that make a label a milestone of the main track. Checked in order;
# the first type whose words appear wins. Labels with an EXCLUDE word belong
# to other tracks or are not deadlines, so they are dropped.
EXCLUDE_WORDS = (
    "workshop", "tutorial", "special session", "proposal", "demo", "poster", "doctoral", "phd forum",
    "competition", "challenge", "panel", "industry", "student", "review", "revision", "rebuttal",
    "open", "opening", "start", "begin", "available", "program", "accommodation", "hotel", "visa",
    "journal", "special issue", "keynote", "late breaking", "late-breaking", "short paper", "position paper",
    "artifact", "artefact", "author response", "response period",
    "phiên đặc biệt", "mở cổng",
)
TYPE_WORDS = (
    ("camera_ready", ("camera", "final version", "final paper", "final manuscript", "final submission",
                      "bản cuối", "bản in", "bản hoàn chỉnh", "bản chỉnh sửa")),
    ("notification", ("notification", "acceptance", "notify", "decision", "thông báo kết quả",
                      "thông báo chấp nhận", "chấp nhận")),
    ("abstract", ("abstract", "tóm tắt")),
    ("registration", ("registration", "early bird", "early-bird", "đăng ký")),
    ("submission", ("submission", "paper due", "full paper", "manuscript", "paper deadline", "papers due",
                    "deadline for papers", "full-text", "full text", "hạn nộp", "nộp bài", "toàn văn",
                    "nộp báo cáo")),
)
# A round or cycle of the main track ("Round 1 Notification", "Submission
# (Round 2)", "Second cycle"): its dates go to the track ``cycle N``, the name
# the deadline lists use.
#
# Some pages number their deadlines instead ("1st deadline", "Notification
# (2nd Deadline)"): each numbered deadline is a cycle too. "IST DEADLINE" at
# the start of a line is "1ST DEADLINE" typed with a capital I (ETLTC).
ROUND_RE = re.compile(r"\b(?:round|cycle)\s*(\d+|one|two|three|four)\b"
                      r"|\b(first|second|third|fourth|1st|2nd|3rd|4th)\s+(?:round|cycle|deadline)\b"
                      r"|^\W*(ist)\s+(?:round|cycle|deadline)\b", re.I)
ROUND_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "first": 1, "second": 2, "third": 3, "fourth": 4,
                 "1st": 1, "2nd": 2, "3rd": 3, "4th": 4, "ist": 1}
# A label that is only a numbered deadline ("2ND DEADLINE") is the paper
# deadline of that cycle.
NUMBERED_DEADLINE_RE = re.compile(
    r"^\W*(?:first|second|third|fourth|1st|2nd|3rd|4th|ist)\s+(?:paper\s+|submission\s+)?deadline\W*$", re.I)
# A call for short abstracts only ("1-page abstract submission deadline"),
# apart from the paper deadline: its own track.
ABSTRACT_CALL_RE = re.compile(
    r"\b(?:\d+|one|two)[\s-]*pages?\s+abstracts?\b|\babstracts?[\s-]+only\b|\bextended\s+abstracts?\b", re.I)
# "Final submission" means the camera-ready version at most conferences but
# the full paper after an abstract at some (WASPAA). The notification date
# tells which.
FINAL_SUBMISSION_RE = re.compile(
    r"\bfinal\s+(?:\d+[\s-]*pages?\s+)?(?:paper\s+)?(?:submission|paper|manuscript)s?\b", re.I)
# The track column of a dates table ("Technical Papers | Round 1
# Notification"): only the main track's rows are kept.
MAIN_TRACK_RE = re.compile(
    r"^(?:technical|research|regular|full|main|long)?\s*(?:papers?|track|research\s+track|technical\s+track)$"
    r"|^(?:main|research|technical|papers?)\s+(?:track|papers?|conference)$|^conference$", re.I)
# A label longer than this, or one with a sentence break, is running text:
# its date is the event, a history or an example, not a deadline.
MAX_LABEL_CHARS = 100
SENTENCE_RE = re.compile(r"[a-z\d)]{2}[.!?]\s+[A-Z]")
DATE_LINK_RE = re.compile(
    r"important[\s_-]*dates?|key[\s_-]*dates|\bdates?\b|deadlines?|call[\s_-]*for[\s_-]*papers?|\bcfp\b"
    r"|submission|thời[\s_-]*hạn|mốc[\s_-]*thời[\s_-]*gian|thư[\s_-]*mời|nộp[\s_-]*bài",
    re.I,
)
SKIP_LINK_RE = re.compile(r"\.(?:pdf|docx?|xlsx?|pptx?|zip|jpe?g|png|gif)(?:$|\?)|^mailto:|^javascript:|^tel:", re.I)

BLOCK_TAGS = {
    "p", "div", "section", "article", "header", "footer", "main", "aside", "nav", "ul", "ol", "table",
    "tbody", "thead", "blockquote", "form", "h1", "h2", "h3", "h4", "h5", "h6", "dl", "figure",
    "figcaption", "title", "address", "center", "hr", "pre",
}
ROW_TAGS = {"li", "tr", "dt"}
CELL_TAGS = {"td", "th", "dd", "time", "span", "small", "b", "strong", "em", "i", "label"}
STRIKE_TAGS = {"del", "s", "strike"}
SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
VOID_TAGS = {"br", "img", "meta", "input", "hr", "link", "source", "wbr", "area", "col", "embed", "param", "track", "base"}


class PageText(HTMLParser):
    """Lines of visible text of an HTML page, with struck-through characters.

    Block elements start a new line. A list item, a table row or a ``<dt>``
    stays on one line, its cells joined by `` | ``, so that a date and its
    label written in two cells of one row are read together. ``<br>`` starts
    a new line outside rows. Characters inside ``<del>``, ``<s>``,
    ``<strike>`` or an element styled ``line-through`` are marked as struck.

    Attributes
    ----------
    lines
        List of dicts ``{"text", "struck", "heading"}``. ``struck`` has one
        bool per character, ``heading`` is the heading level or 0.
    links
        List of ``(href, text)`` in page order.
    title
        Text of ``<title>``.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines = []
        self.links = []
        self.title = ""
        self._chars = []
        self._marks = []
        self._stack = []
        self._skip = 0
        self._rows = 0
        self._heading = 0
        self._line_heading = 0
        self._link = None
        self._in_title = False

    def _struck(self):
        return any(entry[1] for entry in self._stack)

    def _break(self):
        text, marks = _collapse(self._chars, self._marks)
        if text:
            self.lines.append({"text": text, "struck": marks, "heading": self._line_heading})
        self._chars, self._marks = [], []
        self._line_heading = self._heading

    def _separate(self):
        if self._chars and self._chars[-1] not in (" ", "|"):
            self._chars.extend(" | ")
            self._marks.extend([False, False, False])

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag in SKIP_TAGS:
            self._skip += 1
            return
        if tag == "a":
            self._link = [attributes.get("href") or "", []]
        if tag not in VOID_TAGS:
            style = (attributes.get("style") or "").replace(" ", "").lower()
            self._stack.append((tag, tag in STRIKE_TAGS or "line-through" in style))
        if self._skip:
            return
        if tag in ROW_TAGS:
            self._break()
            self._rows += 1
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._break()
            self._heading = int(tag[1])
            self._line_heading = self._heading
        elif tag in BLOCK_TAGS or tag == "br":
            if self._rows:
                self._separate()
            else:
                self._break()
        elif tag in CELL_TAGS and self._rows and tag in ("td", "th", "dd", "time"):
            self._separate()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
            return
        if tag == "a" and self._link is not None:
            self.links.append((self._link[0], re.sub(r"\s+", " ", "".join(self._link[1])).strip()))
            self._link = None
        for position in range(len(self._stack) - 1, -1, -1):
            if self._stack[position][0] == tag:
                del self._stack[position:]
                break
        if self._skip:
            return
        if tag in ROW_TAGS:
            self._break()
            self._rows = max(0, self._rows - 1)
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._break()
            self._heading = 0
            self._line_heading = 0
        elif tag in BLOCK_TAGS:
            if self._rows:
                self._separate()
            else:
                self._break()

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._skip:
            return
        if self._link is not None:
            self._link[1].append(data)
        struck = self._struck()
        self._chars.extend(data)
        self._marks.extend([struck] * len(data))

    def close(self):
        super().close()
        self._break()


def _collapse(chars, marks):
    """Collapse white space of a line and keep the struck marks aligned.

    Parameters
    ----------
    chars
        Characters of the line.
    marks
        One bool per character.

    Returns
    -------
    A tuple ``(text, marks)``.
    """
    out_chars, out_marks = [], []
    for char, mark in zip(chars, marks):
        if char.isspace() or char == "​":
            if out_chars and out_chars[-1] != " ":
                out_chars.append(" ")
                out_marks.append(mark)
            continue
        out_chars.append(char)
        out_marks.append(mark)
    while out_chars and out_chars[-1] in " |":
        out_chars.pop()
        out_marks.pop()
    while out_chars and out_chars[0] in " |":
        out_chars.pop(0)
        out_marks.pop(0)
    return "".join(out_chars), out_marks


def page_text(html_text):
    """Parse an HTML page into lines and links.

    Parameters
    ----------
    html_text
        Page source.

    Returns
    -------
    A :class:`PageText` after parsing.
    """
    parser = PageText()
    parser.feed(html_text[:MAX_PARSE_CHARS])
    parser.close()
    return parser


def milestone_type(label):
    """Milestone type of a main-track label, or ``None`` when unsure.

    Parameters
    ----------
    label
        Label as the page writes it, for example ``Manuscript submission
        deadline`` or ``Hạn nộp bản in``.

    Returns
    -------
    ``submission``, ``abstract``, ``notification``, ``camera_ready``,
    ``registration`` or ``None``.
    """
    text = " " + re.sub(r"\s+", " ", (label or "").lower().replace("_", " ")) + " "
    if not re.search(r"[^\W\d_]", text):
        return None
    if any(word in text for word in EXCLUDE_WORDS) or is_news_line(text):
        return None
    for name, words in TYPE_WORDS:
        if any(word in text for word in words):
            if name == "notification" and ("abstract" in text or "tóm tắt" in text):
                return None
            if name == "registration" and re.search(r"paper registration|abstract registration|đăng ký (?:bài|tóm tắt)", text):
                return "abstract" if "abstract" in text else "submission"
            return name
    return None


def fold_review_rounds(by_type):
    """Fold "rounds" that are review stages, not submission cycles, into main.

    A page can say "First round notification" for a review stage of its one
    paper deadline: an early reject notice (CRYPTO 2027), or the only
    decision before revisions (IPDPS 2027). Such a round has no submission
    or abstract date of its own while the main track has one, so it is no
    submission cycle.

    For each type the main track lacks, the latest such date of the review
    rounds moves to main: SIGCSE 2027's second-round notification and
    camera-ready become the main ones, EuroVis 2027's only notification
    stays. Dates of a type main already has are left out (CRYPTO's early
    reject notice beside its final notification).

    Parameters
    ----------
    by_type
        Dict ``(track, type) -> milestone``, changed in place.

    Returns
    -------
    The milestones left out, for the record's ``extra``.
    """
    opening = ("abstract", "submission")
    if not any(("main", kind) in by_type for kind in opening):
        return []
    cycles = {track for track, _ in by_type if track.startswith("cycle ")}
    rounds = [track for track in sorted(cycles) if not any((track, kind) in by_type for kind in opening)]
    entries = [by_type.pop(key) | {"kind": key[1]} for key in list(by_type) if key[0] in rounds]
    left_out = []
    for kind in sorted({entry["kind"] for entry in entries}):
        same = [entry for entry in entries if entry["kind"] == kind]
        if ("main", kind) not in by_type:
            dated = [entry for entry in same if as_day(entry["at"])]
            if dated:
                chosen = max(dated, key=lambda entry: as_day(entry["at"]))
                same.remove(chosen)
                moved = {key: value for key, value in chosen.items() if key != "kind"}
                moved["track"] = "main"
                by_type[("main", kind)] = moved
        left_out += [{key: value for key, value in entry.items() if key != "kind"} for entry in same]
    return left_out


def round_track(text):
    """``cycle N`` when the text names a round or cycle, else ``None``."""
    match = ROUND_RE.search(text or "")
    if not match:
        return None
    word = next(group for group in match.groups() if group).lower()
    return f"cycle {ROUND_NUMBERS.get(word) or int(word)}"


def read_label(label, line_text, acronym=None):
    """Track and type of a dates line.

    Parameters
    ----------
    label
        Label from :func:`label_of`.
    line_text
        Whole line, which keeps the text in brackets (``Submission (Round
        2)``).
    acronym
        Acronym of the edition, which can name the main track column.

    Returns
    -------
    A tuple ``(track, type, label)``. ``type`` is ``None`` when the line is
    no main-conference deadline; it is ``final`` for a "final submission"
    label, settled by :func:`settle_final`.
    """
    if len(label) > MAX_LABEL_CHARS or SENTENCE_RE.search(label):
        return "main", None, label
    parts = [part.strip(BULLETS + " .") for part in label.split("|")]
    parts = [part for part in parts if part]
    if len(parts) >= 2 and milestone_type(parts[0]) is None and milestone_type(" ".join(parts[1:])):
        # A table with a track column: other tracks are left out.
        column = re.sub(r"\s+", " ", parts[0]).strip()
        if not (MAIN_TRACK_RE.match(column) or (acronym and fold(column) == fold(acronym))):
            return "main", None, label
        label = " ".join(parts[1:])
    track = round_track(line_text) or "main"
    if ABSTRACT_CALL_RE.search(label):
        rest = ABSTRACT_CALL_RE.sub(" ", label)
        kind = milestone_type(rest)
        if kind in ("abstract", "submission", None) and re.search(r"submi|deadline|due|nộp", rest, re.I):
            return "abstracts", "submission", label
        if kind in ("notification", "camera_ready"):
            return "abstracts", kind, label
        return track, None, label
    kind = milestone_type(label)
    if kind is None and NUMBERED_DEADLINE_RE.match(label):
        kind = "submission"
    if (kind in ("camera_ready", "submission") and FINAL_SUBMISSION_RE.search(label)
            and not re.search(r"camera|version", label, re.I)):
        kind = "final"
    return track, kind, label


def as_day(text):
    """Date of a milestone text, or ``None``."""
    try:
        return date_parser.parse_date(re.sub(r"\s+\d{1,2}[:.h]\d\d.*$", "", text or "").strip())
    except (TypeError, ValueError):
        return None


def settle_final(by_key):
    """Type the "final submission" dates of each track.

    A final submission before the track's notification is the paper
    deadline (after an abstract); after it, or with no notification, it is
    the camera-ready version. A slot already filled keeps its date.
    """
    for track, kind in [key for key in by_key if key[1] == "final"]:
        entry = by_key.pop((track, kind))
        day = as_day(entry["at"])
        notified = by_key.get((track, "notification"))
        notified_day = as_day(notified["at"]) if notified else None
        if day and notified_day and day < notified_day:
            new_type = "submission"
        else:
            new_type = "camera_ready"
        if (track, new_type) not in by_key:
            entry["type"] = new_type
            by_key[(track, new_type)] = entry


def order_tracks(by_key, start=None, end=None):
    """Drop dates that put a track in an impossible order.

    Parameters
    ----------
    by_key
        Dict from ``(track, type)`` to milestone, changed in place.
    start, end
        Event dates, or ``None``.

    Returns
    -------
    A list of ``{"track", "type", "at", "label"}`` for the dates taken out.
    """
    dropped = []
    for track in sorted({track for track, _ in by_key}):
        dates = {kind: as_day(entry["at"]) for (name, kind), entry in by_key.items()
                 if name == track and kind in milestone_order.ORDER}
        _, _, out = milestone_order.repair({kind: day for kind, day in dates.items() if day}, start, end)
        for kind in out:
            entry = by_key.pop((track, kind))
            dropped.append({"track": track, "type": kind, "at": entry["at"], "label": entry["label"]})
    return dropped


def find_dates(line):
    """Dates written in one line.

    Parameters
    ----------
    line
        Line dict from :class:`PageText`.

    Returns
    -------
    A list of dicts ``{"text", "start", "end", "struck", "time", "tz"}``.
    ``text`` holds the date and its time when one follows it.
    """
    text = line["text"]
    found = []
    for match in DATE_RE.finditer(text):
        marks = [mark for char, mark in zip(text[match.start():match.end()], line["struck"][match.start():match.end()])
                 if not char.isspace() and char not in ",."]
        struck = bool(marks) and sum(marks) * 2 >= len(marks)
        after = TIME_ZONE_RE.match(text[match.end():match.end() + 40])
        value = match.group(0).strip()
        zone = None
        end = match.end()
        if after:
            if after.group("time"):
                value = f"{value} {after.group('time').strip()}"
            if after.group("tz"):
                zone = re.sub(r"\s+", "", after.group("tz"))
                zone = "AoE" if zone.lower() in ("aoe", "anywhereonearth") else zone.rstrip("hH")
            if after.group("time") or after.group("tz"):
                end = match.end() + after.end()
        found.append({"text": value, "start": match.start(), "end": end, "struck": struck, "zone": zone})
        follower = _follower(text, end, value, line["struck"])
        if follower:
            found.append(follower)
    return found


def _follower(text, position, value, struck_marks):
    """A later day written right after a full date without its year.

    "2ND DEADLINE: 22nd December 2026 30th December" moves the deadline to
    December 30 without striking the old date. A day and month (no year)
    that follows a full date directly, and falls after it in the same year
    and less than :data:`FOLLOWER_DAYS` later, is that new date. It is
    returned with ``follows`` set, so :func:`resolve_dates` takes it as the
    current date and the full date as the previous one.
    """
    match = FOLLOWER_RE.match(text[position:position + 60])
    if not match:
        return None
    first = as_day(value)
    if first is None:
        return None
    candidate = f"{match.group('day').strip()} {first.year}"
    later = as_day(candidate)
    if later is None or not timedelta(0) < later - first <= timedelta(days=FOLLOWER_DAYS):
        return None
    start, end = position + match.start("day"), position + match.end("day")
    marks = [mark for char, mark in zip(text[start:end], struck_marks[start:end]) if not char.isspace()]
    struck = bool(marks) and sum(marks) * 2 >= len(marks)
    return {"text": candidate, "start": start, "end": end, "struck": struck, "zone": None, "follows": True}


def label_of(text, found):
    """Line text without its dates, times, zones and bullets.

    Parameters
    ----------
    text
        Line text.
    found
        Dates of the line from :func:`find_dates`.

    Returns
    -------
    The remaining words, stripped.
    """
    pieces, position = [], 0
    for item in found:
        pieces.append(text[position:item["start"]])
        position = item["end"]
    pieces.append(text[position:])
    rest = " ".join(pieces)
    rest = re.sub(r"\((?:[^()]*?)\)", " ", rest)
    rest = re.sub(r"\b(?:extended|postponed|moved|firm|hard|closed|new|to|from|was|on|by|until|before|deadline extended)\b\s*$", " ", rest, flags=re.I)
    rest = re.sub(r"\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b\.?,?", " ", rest, flags=re.I)
    rest = re.sub(r"\s+", " ", rest)
    return rest.strip(BULLETS + " .,;")


def resolve_dates(text, found):
    """Pick the current date of a line and the earlier dates it shows.

    Parameters
    ----------
    text
        Line text.
    found
        Dates of the line from :func:`find_dates`.

    Returns
    -------
    A tuple ``(current, previous)`` where ``current`` is a date dict and
    ``previous`` a list of date texts, or ``(None, [])`` when the line is
    ambiguous (several dates and nothing that says which one holds).
    """
    if not found:
        return None, []
    current = []
    previous = []
    for item in found:
        before = text[max(0, item["start"] - 30):item["start"]]
        if item["struck"] or PREVIOUS_BEFORE_RE.search(before):
            previous.append(item)
        else:
            current.append(item)
    if not current:
        # Every date is struck (for example a closed, extended deadline):
        # the last one is the latest value the page shows.
        return previous[-1], [item["text"] for item in previous[:-1]]
    if len(current) == 1:
        return current[0], [item["text"] for item in previous]
    if len(current) == 2 and current[1].get("follows"):
        return current[1], [item["text"] for item in previous] + [current[0]["text"]]
    chosen = [item for item in current if CURRENT_BEFORE_RE.search(text[max(0, item["start"] - 30):item["start"]])]
    if len(chosen) == 1:
        others = [item for item in found if item is not chosen[0]]
        return chosen[0], [item["text"] for item in others]
    if EXTEND_RE.search(text):
        return current[-1], [item["text"] for item in found if item is not current[-1]]
    return None, []


def is_place(text, countries):
    """The text as a place when it ends with a country name.

    Parameters
    ----------
    text
        Candidate text such as ``Da Nang, Vietnam``.
    countries
        Folded country names, from :func:`country_names`.

    Returns
    -------
    The cleaned place text, or ``None``.
    """
    value = re.sub(r"\s+", " ", (text or "")).strip(BULLETS + " .,;")
    if not value or len(value) > 140 or "@" in value or "http" in value.lower():
        return None
    if NOT_PLACE_RE.search(value):
        return None
    parts = [part.strip(" .") for part in value.split(",") if part.strip(" .")]
    if len(parts) < 2:
        return None
    if fold(parts[-1]) not in countries:
        return None
    if DATE_RE.search(value) or WHEN_RE.search(value):
        return None
    return value


def city_tail(text):
    """The place name at the end of a phrase.

    A place found in running text can carry the words before it
    ("Transportation in Quy Nhon", "welcoming the community to Ho Chi Minh
    City"). When the phrase has a lower-case word, only the run of words after
    the last one is kept.

    Parameters
    ----------
    text
        First part of a place, before the country.

    Returns
    -------
    The place name, or the text unchanged when it has no lower-case word.
    """
    words = text.split()
    lower = [index for index, word in enumerate(words) if word[:1].islower()]
    if not lower or lower[-1] == len(words) - 1:
        return text
    return " ".join(words[lower[-1] + 1:])


def country_names(path=COUNTRY_ALIASES):
    """Folded country names known to the normalizer.

    Parameters
    ----------
    path
        Country alias file of the taxonomy.

    Returns
    -------
    A set of folded names.
    """
    aliases = {}
    if Path(path).exists():
        aliases = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    names, _ = build_country_index(aliases)
    return set(names)


def title_pattern(acronym, year, name):
    """Regular expression for lines that carry the event's title.

    Parameters
    ----------
    acronym
        Acronym of the edition.
    year
        Edition year.
    name
        Full name or ``None``.

    Returns
    -------
    A function ``line_text -> bool``.
    """
    patterns = []
    if acronym and year:
        patterns.append(re.compile(rf"(?<![\w-]){re.escape(acronym)}\s*['’\-]?\s*(?:{year}|'{str(year)[2:]})(?!\d)", re.I))
    core = None
    if name:
        core = fold(re.sub(r"\b(?:19|20)\d\d\b|\([^)]*\)|^\s*(?:the\s+)?\d+(?:st|nd|rd|th)\s+", " ", name))
        core = re.sub(r"^(?:the|ieee|acm)\s+", "", core.strip()).strip()
        if len(core) < 20:
            core = None

    def matches(text):
        if any(pattern.search(text) for pattern in patterns):
            return True
        return bool(core) and core in fold(text)
    return matches


def _year_ok(text, year, allowed):
    """Whether every year written in ``text`` is in ``allowed``.

    Parameters
    ----------
    text
        Date text.
    year
        Edition year, or ``None`` to accept anything.
    allowed
        Accepted offsets from the edition year.

    Returns
    -------
    True when the date fits the edition.
    """
    if not year:
        return True
    years = [int(value) for value in re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", text)]
    return bool(years) and all(value - year in allowed for value in years)


def _when_candidate(text, year):
    """An event date range written in ``text`` that fits the edition year."""
    match = WHEN_RE.search(text)
    if match and _year_ok(match.group(0), year, (0,)):
        return match.group(0).strip()
    return None


def _full_range(text):
    start, end = date_parser.parse_range(text)
    return bool(start and end)


def _bare_when(text, when, countries):
    """Whether ``text`` holds nothing but the range ``when``, clock times and a place."""
    rest = CLOCK_RE.sub(" ", text.replace(when, " ")).strip(BULLETS + " .,;@")
    return not re.search(r"[^\W\d_]", rest) or bool(is_place(rest, countries))


def page_when(lines, year, countries):
    """Event dates written anywhere on the page with no label.

    Two kinds of line count: a line that is only a full range of the edition
    year, with clock times or a place ("08h00 - 17h00 (15 -17, October,
    2026)", "June 28 - July 2, 2027"), and a sentence about the event that
    gives such a range ("The 19th FAIR Conference will be held ... on October
    8-9, 2026"). Every such range on the page must give the same days, so a
    page that lists several events gives none.

    Returns
    -------
    A list with the range text, or an empty list.
    """
    found = []
    for index, line in enumerate(lines):
        text = line["text"]
        if len(text) > 600:
            continue
        when = _when_candidate(text, year)
        if not when or not _full_range(when):
            continue
        bare = len(text) <= 200 and _bare_when(text, when, countries)
        # A sentence can break before its dates ("Hội thảo ... sẽ được tổ
        # chức" / "tại Hà Nội vào các ngày 7 - 8 tháng 11 năm 2026").
        sentence = text if index == 0 else f"{lines[index - 1]['text'][-300:]} {text}"
        if bare or (HELD_WHEN_RE.search(sentence) and EVENT_WORD_RE.search(sentence)):
            found.append(when)
    days = {date_parser.parse_range(value) for value in found}
    return found[:1] if len(days) == 1 else []


def extract_page(html_text, acronym=None, year=None, name=None, countries=None):
    """Read important dates, event dates and place from one page.

    Parameters
    ----------
    html_text
        Page source.
    acronym, year, name
        Edition the page belongs to. They locate the title and reject dates
        of other years: deadlines must be in the edition year or the year
        before, event dates in the edition year.
    countries
        Folded country names, see :func:`country_names`.

    Returns
    -------
    A dict with ``milestones`` (raw milestone dicts), ``when``, ``location``,
    ``found`` (names of what was found), ``links`` and ``text`` (all
    visible text, for year checks).
    """
    countries = countries if countries is not None else country_names()
    parsed = page_text(html_text)
    lines = parsed.lines
    result = {"milestones": [], "when": None, "location": None, "venue": None, "found": [], "links": parsed.links,
              "text": "\n".join(line["text"] for line in lines), "title": parsed.title.strip(), "venues": []}
    deadline_years = (-1, 0) if year else None
    by_type = {}
    when_labelled = []

    def add(mtype, label, found, text, track="main"):
        current, previous = resolve_dates(text, found)
        if current is None:
            return
        if deadline_years and not _year_ok(current["text"], year, deadline_years):
            return
        if (track, mtype) in by_type:
            return
        previous = [value for value in previous if not deadline_years or _year_ok(value, year, (-1, 0))]
        by_type[(track, mtype)] = milestone(mtype, label, current["text"], track=track,
                                            timezone_name=current["zone"] or section_zone[0], previous=previous)

    section_zone = [None]
    # 1. Important dates blocks.
    starts = [index for index, line in enumerate(lines) if len(line["text"]) <= 60 and SECTION_RE.match(line["text"])]
    for start in starts:
        rest = SECTION_RE.match(lines[start]["text"]).group("rest")
        zone = ZONE_IN_TEXT_RE.search(rest or "")
        section_zone[0] = re.sub(r"\s+", "", zone.group(1)) if zone else None
        level = lines[start]["heading"]
        block = []
        for index in range(start + 1, min(len(lines), start + 1 + SECTION_LINES)):
            heading = lines[index]["heading"]
            if heading and (not level or heading <= level):
                break
            if SECTION_RE.match(lines[index]["text"]) and len(lines[index]["text"]) <= 60:
                break
            block.append(lines[index])
        # A date alone on its line takes the label of a neighbouring line.
        # Which side comes first follows the block: when it opens with a
        # label ("Full Paper Submission", then "15 December, 2026"), labels
        # stand before their dates, so the previous line is tried first.
        first = next((line for line in block if line["text"].strip(BULLETS + " .")), None)
        labels_first = bool(first) and not find_dates(first) and not _when_candidate(first["text"], year)
        sides = (-1, 1) if labels_first else (1, -1)
        for position, line in enumerate(block):
            found = find_dates(line)
            when = _when_candidate(line["text"], year)
            if not found and not when:
                continue
            label = label_of(line["text"], found)
            if when and not re.search(r"[^\W\d_]{3,}", label_of(line["text"].replace(when, " "), [])):
                near = [block[position + side]["text"].strip(BULLETS + " .") for side in sides
                        if 0 <= position + side < len(block) and not find_dates(block[position + side])]
                if near and (CONFERENCE_LABEL_RE.match(near[0]) or CONFERENCE_SHORT_RE.match(near[0])):
                    when_labelled.append(when)
                    continue
            if when and (CONFERENCE_LABEL_RE.match(label_of(line["text"].replace(when, " "), []))
                         or CONFERENCE_SHORT_RE.match(label_of(line["text"].replace(when, " "), []))):
                when_labelled.append(when)
                continue
            if CONFERENCE_LABEL_RE.match(label) or CONFERENCE_SHORT_RE.match(label):
                current, _ = resolve_dates(line["text"], found)
                if current and _year_ok(current["text"], year, (0,)):
                    when_labelled.append(current["text"])
                continue
            track, mtype, label = read_label(label, line["text"], acronym)
            if mtype is None and not re.search(r"[^\W\d_]{3,}", label):
                for neighbour in (position + sides[0], position + sides[1]):
                    if 0 <= neighbour < len(block) and not find_dates(block[neighbour]):
                        candidate = block[neighbour]["text"].strip(BULLETS + " .")
                        if len(candidate) <= 80:
                            track, mtype, found_label = read_label(candidate, block[neighbour]["text"], acronym)
                            if mtype:
                                label = found_label
                                break
            if mtype:
                add(mtype, label, found, line["text"], track)
        section_zone[0] = None
    if by_type:
        result["found"].append("important_dates")
    # 2. "Label: date" lines anywhere, only when no block gave anything.
    if not by_type:
        for line in lines:
            if len(line["text"]) > 240:
                continue
            found = find_dates(line)
            if not found:
                continue
            match = LABELLED_LINE_RE.match(line["text"][:found[0]["start"]])
            if not match:
                continue
            label = match.group("label").strip(BULLETS + " .")
            track, mtype, label = read_label(label, line["text"], acronym)
            if mtype:
                add(mtype, label, found, line["text"], track)
        if by_type:
            result["found"].append("labelled_dates")
    settle_final(by_type)
    # 3. Event dates on a labelled line.
    for index, line in enumerate(lines):
        if when_labelled:
            break
        if len(line["text"]) > 200:
            continue
        # A label alone on its line ("CONFERENCE DATE"), the dates on the next.
        if len(line["text"]) <= 60 and CONFERENCE_LABEL_RE.match(line["text"]):
            for following in lines[index + 1:index + 3]:
                when = _when_candidate(following["text"], year)
                if when:
                    when_labelled.append(when)
                    break
            continue
        when = _when_candidate(line["text"], year)
        found = find_dates(line)
        if not when and not found:
            continue
        cut = line["text"].find(when) if when else found[0]["start"]
        head = line["text"][:cut]
        if CONFERENCE_LABEL_RE.match(head.rstrip(" :：–-") + ":") or CONFERENCE_LABEL_RE.match(head):
            if when:
                when_labelled.append(when)
            else:
                current, _ = resolve_dates(line["text"], found)
                if current and _year_ok(current["text"], year, (0,)):
                    when_labelled.append(current["text"])
    # 4. Event dates and place right after the title.
    matches_title = title_pattern(acronym, year, name)
    when_near, place_near = [], None
    for index, line in enumerate(lines):
        if not matches_title(line["text"]):
            continue
        for following in lines[index + 1:index + 4]:
            text = following["text"]
            when = _when_candidate(text, year)
            rest = text.replace(when, " ").strip(" @|:;,–—-·•") if when else text
            # Inline elements can put the dates and the place on one line:
            # "July 16–17, 2027 Da Nang, Vietnam", "Nov.22-25, 2026 @
            # KitaKyushu, Japan".
            if when and (len(when) >= 0.6 * len(text.strip(BULLETS + " .")) or is_place(rest, countries)):
                when_near.append(when)
            if place_near is None:
                place_near = is_place(rest, countries)
        # A banner can put "Hiroshima, Japan | August 23 - 25, 2027" above
        # the title.
        for before in lines[max(0, index - 2):index]:
            when = _when_candidate(before["text"], year)
            if when and _bare_when(before["text"], when, countries):
                when_near.append(when)
    when_page = [] if when_labelled or when_near else page_when(lines, year, countries)
    if when_labelled:
        result["when"] = when_labelled[0]
        result["found"].append("when_labelled")
    elif when_near:
        full = [value for value in when_near if _full_range(value)]
        result["when"] = (full or when_near)[0]
        result["found"].append("when_title")
    elif when_page:
        result["when"] = when_page[0]
        result["found"].append("when_page")
    event_start, event_end = date_parser.parse_range(result["when"]) if result["when"] else (None, None)
    # Order first, so a main date that breaks the order (I2MTC's stray
    # "Accept/Reject Notification" before its paper deadline) does not keep
    # a review round's date out of main; then check main again.
    result["dropped"] = order_tracks(by_type, event_start, event_end)
    result["review_rounds"] = fold_review_rounds(by_type)
    result["dropped"] += order_tracks(by_type, event_start, event_end)
    order = ("abstract", "submission", "notification", "camera_ready", "registration")
    tracks = sorted({track for track, _ in by_type}, key=lambda name: (name != "main", name))
    result["milestones"] = [by_type[(track, kind)] for track in tracks for kind in order if (track, kind) in by_type]
    # 5. Place: next to the title, in a venue block, or "will be held at".
    place, how = place_near, "place_title" if place_near else None
    if not place:
        for index, line in enumerate(lines):
            match = VENUE_RE.match(line["text"]) if len(line["text"]) <= 160 else None
            if not match:
                continue
            rest = match.group("rest").strip()
            candidate = is_place(rest, countries) if rest else None
            if not candidate and len(rest) <= 3:
                for following in lines[index + 1:index + 3]:
                    candidate = is_place(following["text"], countries)
                    if candidate:
                        break
            if candidate:
                place, how = candidate, "place_venue"
                break
    if not place:
        for line in lines:
            text = line["text"]
            if len(text) > 600 or not (matches_title(text) or re.search(r"conference|symposium|hội\s+(?:nghị|thảo)", text, re.I)):
                continue
            match = HELD_RE.search(text)
            if match:
                candidate = is_place(match.group("place"), countries)
                if candidate:
                    place, how = candidate, "place_sentence"
                    break
    if place:
        # The normalizer reads the first part of a location as the city, so a
        # full venue address keeps only its last two parts ("Da Nang City,
        # Vietnam"); the address as written goes to ``venue``.
        parts = [part.strip() for part in re.sub(r"\([^)]*\)", " ", place).split(",") if part.strip()]
        kept = parts[-2:] if len(parts) > 2 else parts
        kept[0] = city_tail(kept[0])
        result["location"] = ", ".join(kept)
        result["venue"] = place
        result["found"].append(how)
    # 6. Sites of an edition held in several places.
    result["venues"] = extract_sites(lines, year, countries, acronym)
    if result["venues"]:
        result["found"].append("venues")
    return result


def site_list(text, countries):
    """Places listed after "held in" when there are two or more.

    ``Sydney, Atlanta, and Paris`` gives three names; ``Sydney, Australia and
    Atlanta, USA`` gives two places with their countries.
    """
    text = re.split(r"\s+(?:from|on|between|during|this|next|(?:in|at)\s+(?:19|20)\d\d)\b|\s*\(", text, maxsplit=1)[0]
    # A list of sites joins its last two with "and" or "&". Without one the
    # commas belong to one address: "Seattle, Washington", "Salt Lake City,
    # Utah, USA", "Arizona State University, Tempe, AZ".
    if not re.search(r"\s(?:and|&)\s", text):
        return []
    items = [item.strip(" .") for item in re.split(r",\s*(?:and\s+|&\s*)?|\s+(?:and|&)\s+", text) if item.strip(" .")]
    places = []
    for item in items:
        if places and (fold(item) in countries or re.fullmatch(r"[A-Z]{2}", item)) and places[-1].count(",") < 2:
            places[-1] = f"{places[-1]}, {item}"
        elif SITE_NAME_RE.match(item) and fold(item) not in countries and not NOT_SITE_RE.search(item):
            places.append(item)
        else:
            return []
    return places if len(places) > 1 else []


def extract_sites(lines, year, countries, acronym=None):
    """Sites of an edition held in several places, as the page lists them.

    Two layouts are read. A sentence "... will be held in Sydney, Atlanta, and
    Paris" lists the sites; each site's own entry ("Sydney", "(Main)", "Dec 6
    - 12", on one line or the next two) gives its role and dates. Without
    the sentence, two or more such entries with a role in brackets, one of
    them not the main site, make the list.

    Parameters
    ----------
    lines
        Lines of :func:`page_text`.
    year
        Edition year, added to dates written without one.
    countries
        Folded country names.
    acronym
        Edition acronym. The "held in" sentence must name it or say that it
        is about the conference, so the rooms of a session are not read.

    Returns
    -------
    A list of ``{location, role, when}``, empty when the page names fewer
    than two sites.
    """
    texts = [line["text"].strip() for line in lines]
    names = []
    for text in texts:
        if len(text) > 300:
            continue
        match = HELD_LIST_RE.search(text)
        about = r"\b(?:conference|symposium|workshop|congress|meeting|this\s+year)\b"
        if acronym:
            about += r"|" + re.escape(str(acronym))
        if match and re.search(about, text[:match.start("list")], re.I):
            names = site_list(match.group("list"), countries)
            if names:
                break

    def entry(index):
        """Role and dates next to a site line."""
        window = " ".join(texts[index:index + 3])
        role = SITE_ROLE_RE.search(window)
        when = WHEN_RE.search(window) or DATE_RE.search(window)
        when_text = None
        if when:
            when_text = when.group(0)
        else:
            short = re.search(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}"
                              r"(?:\s*[-–—]\s*\d{1,2})?\b", window, re.I)
            when_text = short.group(0) if short else None
        if when_text and year and not re.search(r"\b(?:19|20)\d\d\b", when_text):
            when_text = f"{when_text}, {year}"
        return (role.group("role").lower() if role else None), when_text

    def site_line(name):
        for index, text in enumerate(texts):
            role = SITE_ROLE_RE.search(text)
            head = (text[:role.start()] if role else text).strip(" -–—:|")
            if fold(head.split(",")[0]) == fold(name.split(",")[0]) and len(text) <= 80:
                return index
        return None

    sites = []
    if names:
        for name in names:
            index = site_line(name)
            role, when = entry(index) if index is not None else (None, None)
            sites.append({"location": name, "role": role, "when": when})
        return sites
    for index, text in enumerate(texts):
        role = SITE_ROLE_RE.search(text)
        head = (text[:role.start()] if role else text).strip(" -–—:|")
        if not role and index + 1 < len(texts) and SITE_ROLE_RE.fullmatch(texts[index + 1]):
            role = SITE_ROLE_RE.search(texts[index + 1])
        if not role or not SITE_NAME_RE.match(head) or fold(head) in countries:
            continue
        if any(fold(site["location"]) == fold(head) for site in sites):
            continue
        _, when = entry(index)
        sites.append({"location": head, "role": role.group("role").lower(), "when": when})
    if len(sites) > 1 and any(site["role"] != "main" for site in sites):
        return sites
    return []


def same_site(left, right):
    """Whether two URLs are on the same host, ignoring ``www.``."""
    return bool(host_of(left)) and host_of(left) == host_of(right)


def date_links(page_url, links, limit=MAX_FOLLOW):
    """Links of the same site that may lead to important dates.

    Parameters
    ----------
    page_url
        Address of the page the links were read on.
    links
        ``(href, text)`` pairs from :class:`PageText`.
    limit
        Most links to return.

    Returns
    -------
    Absolute URLs, best first: "important dates" before "dates" before
    "call for papers" before "submission".
    """
    ranked = []
    seen = {page_url.split("#")[0].rstrip("/")}
    for href, text in links:
        if not href or href.startswith("#") or SKIP_LINK_RE.search(href):
            continue
        url = urllib.parse.urljoin(page_url, href).split("#")[0]
        if not url.startswith(("http://", "https://")) or not same_site(url, page_url):
            continue
        if url.rstrip("/") in seen:
            continue
        haystack = f"{text} {urllib.parse.unquote(urllib.parse.urlsplit(url).path)}"
        if not DATE_LINK_RE.search(haystack):
            continue
        low = haystack.lower()
        if re.search(r"important[\s_-]*dates?|key[\s_-]*dates|thời[\s_-]*hạn|mốc", low):
            score = 0
        elif re.search(r"\bdates?\b|deadline", low):
            score = 1
        elif re.search(r"call[\s_-]*for[\s_-]*papers?|\bcfp\b", low):
            score = 2
        else:
            score = 3
        seen.add(url.rstrip("/"))
        ranked.append((score, len(ranked), url))
    return [url for _, _, url in sorted(ranked)[:limit]]


def coverage_key(acronym):
    """Slug of a reference series, ``USENIX Security`` -> ``usenixsecurity``."""
    return re.sub(r"[^a-z0-9]", "", str(acronym or "").lower())


def registrable(url):
    """Last two labels of a URL's host, ``meetings.aera.net`` -> ``aera.net``."""
    return ".".join(host_of(url).split(".")[-2:])


def edition_link(page_url, links, acronym, year, names=()):
    """Link from a series page to the site of one edition, or ``None``.

    A series page (``conf.laas.fr/esorics``, ``ieee-icnp.org``) often names
    the next edition and links to its own site (``www.esorics2027.org``,
    ``icnp26.cs.ucr.edu``), where the dates are. A link counts when its
    address or text names the acronym together with the year, written with
    four or two digits, and it leads to another page.

    Parameters
    ----------
    page_url
        Address of the series page.
    links
        ``(href, text)`` pairs read on it.
    acronym, year
        Edition looked for.
    names
        Other words of the series (``edition_names``). A link that names one
        of them with the year (``2027 Annual Meeting``) counts too, but only
        on the series' own site or its subdomains, since a society page also
        links to other societies' meetings.

    Returns
    -------
    The absolute URL of the first such link.
    """
    key = re.sub(r"[^a-z0-9]", "", str(acronym or "").lower())
    if not key or not year:
        return None
    forms = (str(year), f"{year % 100:02d}")
    here = page_url.split("#")[0].rstrip("/")
    for href, text in links:
        if not href or href.startswith("#") or SKIP_LINK_RE.search(href):
            continue
        url = urllib.parse.urljoin(page_url, href).split("#")[0]
        if not url.startswith("https://") or url.rstrip("/") == here or is_submission_host(url):
            continue
        address = re.sub(r"[^a-z0-9]", "", urllib.parse.urlsplit(url).netloc.lower() + urllib.parse.urlsplit(url).path.lower())
        words = re.sub(r"[^a-z0-9]", "", str(text or "").lower())
        if any(key + form in address or key + form in words for form in forms):
            return url
        if registrable(url) != registrable(page_url):
            continue
        for name in names or ():
            other = re.sub(r"[^a-z0-9]", "", str(name).lower())
            if other and any(other + form in text_or_address or form + other in text_or_address
                             for form in forms for text_or_address in (words, address)):
                return url
    return None


# Words of a link from a series page to one edition, best first. Pages about
# housing, travel, news or registration rarely carry the dates.
EDITION_LINK_RANKS = (
    re.compile(r"important[\s_-]*dates?|key[\s_-]*dates|deadlines?|\bdates\b", re.I),
    re.compile(r"call[\s_-]*for|\bcfp\b|submi|proposals?|abstracts?", re.I),
    re.compile(r"general[\s_-]*info|participant|about|overview|program|annual[\s_-]*meeting|convention|conference"
               r"|congress", re.I),
)
EDITION_LINK_SKIP = re.compile(r"/news/|/blog/|press|reception|hotel|housing|accommodation|travel|exhibit|sponsor"
                               r"|mobile-app|event-app|registration|register|login|donate|store|shop", re.I)


def edition_links(page_url, links, acronym, year, names=(), limit=3):
    """Links from a series page to pages of one edition, best first.

    Like :func:`edition_link`, but every link that names the edition counts,
    ranked by what it promises (key dates before calls before general pages),
    and links to news, housing or registration pages are left out. A series
    page such as ``aeaweb.org/conference`` links to a dozen ``ASSA 2027``
    pages, and only some of them hold the dates.

    Returns
    -------
    Up to ``limit`` absolute URLs.
    """
    ranked = []
    seen = {page_url.split("#")[0].rstrip("/")}
    for position, (href, text) in enumerate(links):
        url = edition_link(page_url, [(href, text)], acronym, year, names)
        if not url or url.rstrip("/") in seen:
            continue
        seen.add(url.rstrip("/"))
        haystack = f"{text} {urllib.parse.unquote(urllib.parse.urlsplit(url).path)}"
        if EDITION_LINK_SKIP.search(haystack):
            continue
        rank = next((index for index, pattern in enumerate(EDITION_LINK_RANKS) if pattern.search(haystack)),
                    len(EDITION_LINK_RANKS))
        ranked.append((rank, position, url))
    return [url for _, _, url in sorted(ranked)[:limit]]


def edition_when(text, acronym, year, names=()):
    """Event dates that a series page gives in prose, or ``None``.

    Series pages of learned societies write the dates of their next meeting
    in a sentence or under a heading, with no label: "Join us August 6-10,
    2027 in Chicago for the 122nd ASA Annual Meeting", or "SPSP 2027" with
    "February 11 - 13, 2027 - Philadelphia, PA" on the line before. A date
    range of the edition year counts when its line names the series (its
    acronym or one of ``names``), or when the line is mostly the range and
    one of the two lines before or after names the edition with its year.
    """
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    keys = [acronym] + [name for name in names or () if name]

    def names_series(line):
        return any(re.search(rf"(?<![\w-]){re.escape(key)}(?![\w-])", line, re.I) for key in keys if key)

    for index, line in enumerate(lines):
        if len(line) > 300:
            continue
        when = _when_candidate(line, year)
        if not when or not _full_range(when):
            continue
        if names_series(line):
            return when
        rest = line.replace(when, " ").strip(BULLETS + " .,|—–-:")
        if len(rest) <= max(40, len(when)):
            nearby = lines[max(0, index - 2):index] + lines[index + 1:index + 3]
            if any(mentions_edition(other, acronym, year, names) for other in nearby):
                return when
    return None


def is_submission_host(url):
    """Whether a URL is on a submission system or an aggregator."""
    host = host_of(url)
    if not host:
        return True
    return any(host == item or host.endswith("." + item) for item in SUBMISSION_HOSTS)


def page_of_other_year(url, title, year, acronym=None):
    """Year of another edition that a page belongs to, or ``None``.

    A series often keeps last year's site up, and a listing can link it for
    the next edition. Such a page is never read for the edition: its address
    names another year (``pimrc2026.ieee-pimrc.org`` for PIMRC 2027), or its
    title names years and none of them is the edition year.

    Parameters
    ----------
    url
        Address of the page.
    title
        Text of the page's ``<title>``.
    year
        Edition year, or ``None`` (then no page is of another year).
    acronym
        Edition acronym, for two-digit years in the address.

    Returns
    -------
    The other year as an int, or ``None`` when the page may be the edition's.
    """
    if not year:
        return None
    year = int(year)
    if names_other_year(url, year, acronym):
        return min(url_years(url, acronym, near=year), key=lambda found: abs(found - year))
    found = {int(item) for item in re.findall(r"(?<!\d)(?:19[89]\d|20\d\d)(?!\d)", title or "")
             if abs(int(item) - year) <= 3}
    if found and year not in found:
        return min(found, key=lambda item: abs(item - year))
    return None


def read_site(client, url, acronym, year, name, countries, budget):
    """Download a homepage, and up to two date pages, and extract from them.

    Parameters
    ----------
    client
        :class:`PoliteClient` or a test double with ``get``.
    url
        Homepage address.
    acronym, year, name
        Edition the site belongs to.
    countries
        Folded country names.
    budget
        Function returning False once the request cap is reached.

    Returns
    -------
    A dict with ``status`` (of the homepage), ``pages`` (list of
    ``{url, status}``), ``source_url``, ``milestones``, ``when``,
    ``location``, ``found`` and ``text`` (visible text of the homepage), or
    ``None`` when the cap stopped it before any download.
    """
    if not budget():
        return None
    response = client.get(url)
    pages = [{"url": url, "status": response.status}]
    result = {"status": response.status, "pages": pages, "source_url": url, "milestones": [], "when": None,
              "location": None, "venue": None, "found": [], "text": "", "dropped": [], "review_rounds": [],
              "venues": []}
    if not response.ok:
        return result
    first = extract_page(response.text, acronym, year, name, countries)
    other = page_of_other_year(url, first.get("title"), year, acronym)
    if other is not None:
        # The site of another edition: nothing on it is this edition's. Its
        # text and links stay, so a series page can still be told apart.
        result.update({"other_year": other, "text": first["text"], "links": first["links"]})
        return result
    result.update({key: first[key] for key in ("milestones", "when", "location", "venue", "text", "dropped",
                                               "review_rounds", "venues")})
    result["links"] = first["links"]
    result["found"] = list(first["found"])
    if not first["milestones"]:
        for link in date_links(url, first["links"]):
            if not budget():
                break
            answer = client.get(link)
            pages.append({"url": link, "status": answer.status})
            if not answer.ok:
                continue
            more = extract_page(answer.text, acronym, year, name, countries)
            if page_of_other_year(link, more.get("title"), year, acronym) is not None:
                continue
            if more["milestones"] and not result["milestones"]:
                result["milestones"] = more["milestones"]
                result["dropped"] = more["dropped"]
                result["review_rounds"] = more["review_rounds"]
                result["source_url"] = link
                result["found"] += [item for item in more["found"] if item in ("important_dates", "labelled_dates")]
            if not result["location"] and more["location"]:
                result["venue"] = more["venue"]
            if not result["venues"] and more["venues"]:
                result["venues"] = more["venues"]
                result["found"].append("venues")
            for key in ("when", "location"):
                if not result[key] and more[key]:
                    result[key] = more[key]
                    result["found"] += [item for item in more["found"] if item.startswith(key[:4]) or
                                        (key == "location" and item.startswith("place"))]
            if result["milestones"]:
                break
    result["found"] = sorted(set(result["found"]))
    return result


def load_json(path):
    """Contents of a JSON file, ``{}`` when it is missing or broken."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def load_editions(folder=EDITIONS_DIR):
    """Published editions, one dict per ``editions/<id>.json`` file."""
    editions = []
    for path in sorted(Path(folder).glob("*.json")):
        try:
            editions.append(json.loads(path.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return editions


def missing_parts(edition):
    """What an edition lacks that an official page could give.

    Parameters
    ----------
    edition
        Edition dict from ``data/public/editions``.

    Returns
    -------
    A list among ``submission``, ``dates``, ``country``, ``confirmed`` and
    ``venues`` (sites listed by other sources, not yet read from the
    conference's own page).
    """
    milestones = edition.get("milestones") or []
    main = [item for item in milestones if (item.get("track") or "main") == "main"]
    missing = []
    if not any(item.get("type") == "submission" and item.get("at") for item in main):
        missing.append("submission")
    if not edition.get("start") or not edition.get("end"):
        missing.append("dates")
    country = edition.get("country") or {}
    if not country.get("value") or country.get("status") not in ("resolved", None):
        missing.append("country")
    if main and all(item.get("status") == "tentative" or item.get("time_assumed") for item in main):
        missing.append("confirmed")
    # Sites that only the curated lists give are read again from the
    # conference's own page, which says which one is the main venue.
    if len(edition.get("venues") or []) > 1 and not any(
            str(source.get("source")) == SOURCE for source in edition.get("sources") or []):
        missing.append("venues")
    return missing


def select_editions(editions, today, found=None):
    """Editions worth a visit to their homepage, most useful first.

    Parameters
    ----------
    editions
        Edition dicts.
    today
        :class:`datetime.date` of the run.

    Returns
    -------
    A list of ``(edition, missing)`` pairs. Editions that lack a submission
    deadline come first, then by start date.
    """
    chosen = []
    for edition in editions:
        if any("test" in str(flag) for flag in edition.get("flags") or []):
            continue
        start = edition.get("start")
        if start and start < today.isoformat():
            continue
        homepage = edition.get("homepage")
        if not homepage or not str(homepage).startswith(("http://", "https://")) or is_submission_host(homepage):
            # A website that a search found (homepage_search.py) is read the
            # same way, but kept only when the page names the edition.
            searched = ((found or {}).get(edition.get("id")) or {}).get("url")
            if not searched:
                continue
            edition = dict(edition, homepage=searched, homepage_searched=True)
        missing = missing_parts(edition)
        if missing:
            chosen.append((edition, missing))
    chosen.sort(key=lambda pair: ("submission" not in pair[1], pair[0].get("start") or "9999", pair[0].get("id") or ""))
    return chosen


def load_series(path=SERIES_FILE):
    """Vietnam series from the config file."""
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []


def core_acronym(acronym):
    """An acronym without an ordinal or a year: "10th ISFF2027" gives "ISFF"."""
    text = re.sub(r"^\s*\d+(?:st|nd|rd|th)\s+", "", str(acronym or ""), flags=re.I)
    return re.sub(r"\s*['’-]?\s*(?:19|20)\d\d$", "", text).strip()


def names_edition(text, edition):
    """Whether a page found by a search is the edition's: it names the edition,
    or gives its acronym and its year."""
    text = text or ""
    acronym = core_acronym(edition.get("acronym"))
    year = edition.get("year")
    if not acronym or not year:
        return False
    if mentions_edition(text, acronym, year, [edition.get("name")] if edition.get("name") else ()):
        return True
    return bool(re.search(rf"(?<![A-Za-z0-9]){re.escape(acronym)}(?![a-z])", text, re.I)
                and re.search(rf"(?<!\d){year}(?!\d)", text))


def mentions_edition(text, acronym, year, names=()):
    """Whether a page names the edition.

    The acronym followed by the year (``ACRONYM 2027``, ``ACRONYM'2027``)
    always counts. ``names`` are other words a series puts next to the year
    (``2027 Annual Meeting``, ``Annual Meeting 2027``): they count on either
    side of the year, with at most a few characters between.
    """
    text = text or ""
    if re.search(rf"(?<![\w-]){re.escape(acronym)}\s*['’\-]?\s*{year}(?!\d)", text, re.I):
        return True
    for name in names or ():
        words = r"\s+".join(re.escape(part) for part in str(name).split())
        if not words:
            continue
        if re.search(rf"(?<!\d){year}(?:st|nd|rd|th)?[\s:,–\-]{{1,4}}(?:the\s+)?{words}(?!\w)", text, re.I):
            return True
        if re.search(rf"(?<!\w){words}[\s:,–\-]{{1,4}}{year}(?!\d)", text, re.I):
            return True
    return False


def fill_year(template, year):
    """Address of one edition: ``{year}`` is 2027, ``{yy}`` is 27."""
    return template.replace("{year}", str(year)).replace("{yy}", f"{year % 100:02d}")


def series_targets(series, today):
    """Pages to read for the Vietnam series.

    Parameters
    ----------
    series
        Entries of ``vietnam_series.yaml``.
    today
        Date of the run.

    Returns
    -------
    A list of dicts ``{series, url, years}``: a template gives one target per
    year (current and next), a stable homepage one target with both years.
    """
    years = [today.year, today.year + 1]
    targets = []
    for entry in series:
        if entry.get("url_template"):
            for year in years:
                targets.append({"series": entry, "url": fill_year(entry["url_template"], year), "years": [year]})
        elif entry.get("homepage"):
            targets.append({"series": entry, "url": entry["homepage"], "years": list(years)})
    return targets


def load_reference(paths=REFERENCE_FILES):
    """Entries of the reference files, or an empty list.

    ``paths`` is one file or several: ``reference_series.yaml`` (computing and
    engineering) and ``social_series.yaml`` (social sciences and humanities).
    A missing file gives no entries.
    """
    if isinstance(paths, (str, Path)):
        paths = [paths]
    entries = []
    for path in paths:
        path = Path(path)
        if path.exists():
            entries.extend(yaml.safe_load(path.read_text(encoding="utf-8")) or [])
    return entries


def reference_targets(reference, editions, today):
    """Pages to read for well-known series that the database lacks.

    Parameters
    ----------
    reference
        Entries of ``reference_series.yaml``.
    editions
        Published edition dicts.
    today
        Date of the run.

    Returns
    -------
    Targets as :func:`series_targets` gives them, for every series with an
    address and no unfinished edition. A ``url_template`` gives one target
    per year that the database does not hold yet. From October on only the
    next year is read, except that a stable ``homepage`` of a series the
    database holds no edition of is read for this year too, so a newly
    listed series shows its latest edition.
    """
    from pipeline import coverage

    index = coverage.edition_index(editions)
    # From October on, the current year's editions are over or about to be.
    years = [today.year + 1] if today.month >= 10 else [today.year, today.year + 1]
    targets = []
    for item in reference:
        address = item.get("homepage") or item.get("url_template") or item.get("edition_url")
        if not address or item.get("ended"):
            continue
        keys = sorted({coverage.norm(item["acronym"])} | {coverage.norm(alias) for alias in item.get("aliases") or []} - {""})
        found = coverage.series_status({"keys": keys, "name": item.get("name")}, index, today)
        if found["status"] == "covered":
            continue
        held = {int(edition_id.rsplit("-", 1)[-1]) for edition_id in found["editions"]
                if edition_id.rsplit("-", 1)[-1].isdigit()}
        wanted = list(years)
        if not found["editions"] and today.year not in wanted and item.get("homepage"):
            # A series the database has never held: its stable page still
            # names this year's edition, which then shows up and can be
            # searched until the next one is announced. One page, no extra
            # request.
            wanted.insert(0, today.year)
        entry = {"slug": coverage.norm(item["acronym"]), "acronym": item["acronym"], "name": item.get("name"),
                 "kind": item.get("kind", "conference"), "country": None, "reference": True,
                 "topics": list(item.get("topics") or []), "organiser": None,
                 "edition_names": list(item.get("edition_names") or [])}
        if item.get("url_template"):
            for year in years:
                if year not in held:
                    targets.append({"series": entry, "url": fill_year(item["url_template"], year), "years": [year]})
        else:
            targets.append({"series": entry, "url": item.get("homepage") or item["edition_url"], "years": wanted})
    return targets


def stale_records(folder, today):
    """Held editions whose newest official record was read under older rules.

    Parameters
    ----------
    folder
        ``data/raw/official``.
    today
        Date of the run.

    Returns
    -------
    A dict with ``series`` (set of ``(slug, year)`` of series records) and
    ``editions`` (set of edition ids of gap filling records), for editions
    of this year or later whose newest record carries no ``page_rules`` or
    an older one. Past years are left alone.
    """
    newest = {}
    for path in sorted(Path(folder).glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            key = record.get("source_id")
            if key and (key not in newest or str(record.get("fetched_at") or "") >= str(newest[key].get("fetched_at") or "")):
                newest[key] = record
    stale = {"series": set(), "editions": set()}
    for record in newest.values():
        extra = record.get("extra") or {}
        year = record.get("year")
        if not isinstance(year, int) or year < today.year or (extra.get("page_rules") or 0) >= PAGE_RULES:
            continue
        if extra.get("series"):
            stale["series"].add((extra["series"], year))
        elif extra.get("edition_id"):
            stale["editions"].add(extra["edition_id"])
    return stale


def reread_targets(series, reference, stale_series, done=()):
    """Targets that read held series editions once more under new rules.

    Parameters
    ----------
    series
        Vietnam series entries.
    reference
        Entries of ``reference_series.yaml``.
    stale_series
        ``(slug, year)`` pairs from :func:`stale_records`.
    done
        Targets the run reads anyway. A pair one of them reads for that
        year alone gets no second target.

    Returns
    -------
    Targets as :func:`series_targets` gives them, one per pair and year, so
    a page that also names the next edition still gives the held one.
    """
    from pipeline import coverage

    entries = {}
    for entry in series:
        if entry.get("slug"):
            entries[entry["slug"]] = (dict(entry), entry.get("url_template"), entry.get("homepage"))
    for item in reference:
        if item.get("ended"):
            continue
        slug = coverage.norm(item["acronym"])
        entry = {"slug": slug, "acronym": item["acronym"], "name": item.get("name"),
                 "kind": item.get("kind", "conference"), "country": None, "reference": True,
                 "topics": list(item.get("topics") or []), "organiser": None,
                 "edition_names": list(item.get("edition_names") or [])}
        entries.setdefault(slug, (entry, item.get("url_template"), item.get("homepage") or item.get("edition_url")))
    seen = {(target["series"].get("slug"), tuple(target["years"])) for target in done}
    targets = []
    for slug, year in sorted(stale_series):
        if slug not in entries or (slug, (year,)) in seen:
            continue
        entry, template, homepage = entries[slug]
        url = fill_year(template, year) if template else homepage
        if url:
            targets.append({"series": entry, "url": url, "years": [year]})
    return targets


def load_series_list(path=SERIES_LIST):
    """Entries of ``data/state/series.json``, ``{}`` when missing."""
    from pipeline.normalize import series_state

    return series_state.load(path)


def listed_targets(listed, editions, today, taken=()):
    """Pages to read for the next edition of series seen before.

    Parameters
    ----------
    listed
        Entries of ``data/state/series.json``, series id to entry.
    editions
        Published edition dicts, so a series whose next edition is already
        in the data is skipped.
    today
        Date of the run.
    taken
        Slugs and normalized acronyms already read as Vietnam or reference
        series, which are not read twice.

    Returns
    -------
    Targets as :func:`series_targets` gives them. The wanted years are the
    current and next year (only the next one from October on), newer than
    the newest edition seen. An ``url_template`` gives one target per year,
    a ``stable_homepage`` one target with every wanted year. A series with
    neither, or with its address on a submission system or an aggregator,
    is skipped.
    """
    from pipeline import coverage

    years = [today.year + 1] if today.month >= 10 else [today.year, today.year + 1]
    held = {}
    for edition in editions:
        if edition.get("series_id") and str(edition.get("year") or "").isdigit():
            held.setdefault(edition["series_id"], set()).add(int(edition["year"]))
    taken = {str(item).lower() for item in taken}
    targets = []
    for series_id in sorted(listed):
        item = listed[series_id]
        if not isinstance(item, dict) or not item.get("acronym"):
            continue
        if series_id.lower() in taken or coverage.norm(item["acronym"]) in taken:
            continue
        latest = max([int(item.get("latest_year") or 0)] + sorted(held.get(series_id, ())))
        if latest < today.year - DORMANT_YEARS:
            continue
        wanted = [year for year in years if year > latest and year not in held.get(series_id, ())]
        if not wanted:
            continue
        entry = {"slug": series_id, "acronym": item["acronym"], "name": item.get("name"),
                 "kind": item.get("kind") or "conference", "country": None, "listed": True,
                 "topics": list(item.get("topics") or []), "organiser": None, "edition_names": []}
        template = item.get("url_template")
        homepage = item.get("stable_homepage")
        if template and not is_submission_host(template.replace("{year}", "2000").replace("{yy}", "00")):
            for year in wanted:
                targets.append({"series": entry, "url": fill_year(template, year), "years": [year]})
        elif homepage and not is_submission_host(homepage):
            targets.append({"series": entry, "url": homepage, "years": wanted})
    return targets


def dropped_extra(result):
    """Dates the page had that the record leaves out, for its ``extra``.

    ``dates_out_of_order`` holds dates that broke the milestone order, and
    ``review_rounds`` dates of review stages folded away by
    :func:`fold_review_rounds`. Each key is there only when it has dates.
    """
    extra = {}
    if result.get("dropped"):
        extra["dates_out_of_order"] = result["dropped"]
    if result.get("review_rounds"):
        extra["review_rounds"] = result["review_rounds"]
    return extra


def series_record(target, result, fetched_at):
    """Raw record for a Vietnam series page, or ``None``.

    Parameters
    ----------
    target
        Target from :func:`series_targets`.
    result
        Output of :func:`read_site` for the target's year.
    fetched_at
        ISO time of the run.

    Returns
    -------
    A ``cfp.raw/1`` dict.
    """
    entry = target["series"]
    year = target["year"]
    return raw_record(
        SOURCE, f"{entry['slug']}-{year}", fetched_at,
        source_url=result["source_url"], title=f"{entry['acronym']} {year}", acronym=entry["acronym"], year=year,
        name=entry.get("name"),
        kind=entry.get("kind") if entry.get("reference") or entry.get("listed") else "conference",
        location=result["location"], country=entry.get("country", "Vietnam"),
        when=result["when"], homepage=result.get("edition_site") or target["url"], milestones=result["milestones"],
        topics=list(entry.get("topics") or []),
        extra={"series": entry["slug"], "series_kind": entry.get("kind"), "organiser": entry.get("organiser"),
               "venue": result.get("venue"), "pages_read": result["pages"], "found": result["found"],
               "page_rules": PAGE_RULES, **dropped_extra(result)},
    )


def edition_record(edition, result, fetched_at):
    """Raw record that fills gaps of a published edition.

    Parameters
    ----------
    edition
        Edition dict.
    result
        Output of :func:`read_site`.
    fetched_at
        ISO time of the run.

    Returns
    -------
    A ``cfp.raw/1`` dict.
    """
    return raw_record(
        SOURCE, edition["id"], fetched_at,
        source_url=result["source_url"], acronym=edition.get("acronym"), year=edition.get("year"),
        name=edition.get("name"), location=result["location"], when=result["when"],
        homepage=edition.get("homepage"), milestones=result["milestones"], venues=result.get("venues") or None,
        extra={"edition_id": edition["id"], "venue": result.get("venue"), "pages_read": result["pages"],
               "found": result["found"], **({"sites_rule": SITES_RULE} if result.get("venues") else {}),
               "page_rules": PAGE_RULES, **dropped_extra(result)},
    )


class _Metered:
    """Client wrapper that hands a request slot back once a download ends.

    ``read_site`` asks its budget function for a slot right before each
    ``get``. With many threads, the request log alone would let several
    threads pass the cap at once, so a slot stays taken while its download
    runs and is released afterwards. A page served from the cache adds
    nothing to the log and so costs nothing, as before.
    """

    def __init__(self, client, release):
        self.client = client
        self.release = release

    @property
    def log(self):
        return self.client.log

    def get(self, url):
        try:
            return self.client.get(url)
        finally:
            self.release()


def run(client, today, editions, series, fetched_at, max_requests=DEFAULT_MAX_REQUESTS, limit=None, log=print,
        reference=(), published=None, reference_share=REFERENCE_SHARE, workers=DEFAULT_WORKERS, deadline=None,
        stale=None, listed=None, found=None):
    """Fetch every target and build the raw records.

    Sites are read by ``workers`` threads at once. The client keeps one
    request at a time per host with the host's pause, so many hosts are read
    in parallel while each host is asked as politely as before. The Vietnam
    and reference series are read first, then the gap filling of published
    editions, so a series record still takes precedence over the gap filling
    of the same edition.

    Parameters
    ----------
    client
        :class:`PoliteClient`.
    today
        Date of the run.
    editions
        Published edition dicts.
    series
        Vietnam series entries.
    fetched_at
        ISO time written into the records.
    max_requests
        Cap on network requests (robots.txt included).
    limit
        Most sites to visit, for test runs.
    log
        Function that prints one run log line. Only the calling thread uses
        it.
    reference
        Entries of ``reference_series.yaml``. Those missing from ``editions``
        are read after the Vietnam series.
    published
        Every published edition, to tell which reference series are
        missing. Defaults to ``editions``.
    reference_share
        Part of ``max_requests`` that the Vietnam and reference series may
        use when published editions need gap filling, so that the gap
        filling always gets the rest. The reference targets start at a place that moves every day,
        so a capped run still reaches every series within a few days.
    workers
        Sites read at the same time.
    deadline
        ``time.monotonic()`` value after which no new request starts. Sites
        already being read finish, and their records are kept, so a run that
        runs out of time stops cleanly instead of being killed.
    stale
        Output of :func:`stale_records`: held editions read under older
        page rules. They are read again after the other series and gaps,
        so they use what the run has left.
    listed
        Entries of ``data/state/series.json``. Series of the list whose next
        edition is not in the data are read after the Vietnam and reference
        series, from a different place in the list each day.

    Returns
    -------
    A tuple ``(records, visits)``. ``visits`` lists ``{target, url, status,
    found}`` for the run log, ordered by target.
    """
    records, visits = [], []
    guard = threading.Lock()
    inflight = [0]
    stops = {"cap": 0, "time": 0}

    def release():
        with guard:
            inflight[0] -= 1

    metered = _Metered(client, release)

    def take(cap):
        with guard:
            if deadline is not None and time.monotonic() >= deadline:
                stops["time"] += 1
                return False
            if len(client.log) + inflight[0] >= cap:
                stops["cap"] += 1
                return False
            inflight[0] += 1
            return True

    gaps = list(select_editions(editions, today, found))
    stale = stale or {"series": set(), "editions": set()}
    chosen = {edition.get("id") for edition, _ in gaps}
    again_gaps = [(edition, ["page_rules"]) for edition in editions
                  if edition.get("id") in stale["editions"] and edition.get("id") not in chosen
                  and str(edition.get("homepage") or "").startswith(("http://", "https://"))
                  and not is_submission_host(edition["homepage"])]
    again_gaps.sort(key=lambda pair: (pair[0].get("start") or "9999", pair[0].get("id") or ""))
    if again_gaps:
        # Moves every day, so a capped run still reaches every one within a
        # few runs. One read stamps a record with the new rules, which takes
        # it out of this list.
        shift = today.toordinal() % len(again_gaps)
        again_gaps = again_gaps[shift:] + again_gaps[:shift]
    gaps += again_gaps
    # Requests kept back for the gap filling, when there is any to do.
    reserve = int(max_requests * (1 - reference_share)) if gaps else 0

    def budget():
        return take(max_requests)

    def series_budget():
        return take(max_requests - reserve)

    countries = country_names()
    # B. Vietnam series first: few requests, and their records take
    # precedence over the gap filling of the same edition.
    known = editions if published is None else published
    wanted = reference_targets(reference, known, today)
    if wanted:
        shift = today.toordinal() % len(wanted)
        wanted = wanted[shift:] + wanted[:shift]
    targets = series_targets(series, today) + wanted
    targets += reread_targets(series, reference, stale["series"], targets)
    taken = {target["series"]["slug"] for target in targets}
    taken |= {coverage_key(target["series"]["acronym"]) for target in targets}
    following = listed_targets(listed or {}, known, today, taken)
    if following:
        shift = today.toordinal() % len(following)
        following = following[shift:] + following[:shift]
    targets += following
    if limit is not None:
        targets = targets[:limit]
        gaps = gaps[:max(0, limit - len(targets))]

    def read_series(target):
        entry = target["series"]
        lines = []
        result = read_site(metered, target["url"], entry["acronym"], max(target["years"]), entry.get("name"),
                           countries, series_budget)
        if result is None:
            return None, None, [f"skipped: {target['url']} (stopped before it)"]
        if result["status"] not in (200, 304):
            lines.append(f"{entry['slug']}: {target['url']} -> HTTP {result['status']}")
            return None, {"target": entry["slug"], "url": target["url"], "status": result["status"], "found": []}, lines
        if len(target["years"]) == 1 and not entry.get("listed"):
            year = target["years"][0]
            mentioned = [year] if str(year) in result["text"] else []
        else:
            mentioned = [year for year in target["years"]
                         if mentions_edition(result["text"], entry["acronym"], year, entry.get("edition_names"))]
            mentioned = mentioned[-1:]
        if not mentioned:
            lines.append(f"{entry['slug']}: {target['url']} -> HTTP {result['status']}, no edition of {target['years']} named")
            return None, {"target": entry["slug"], "url": target["url"], "status": result["status"],
                          "found": ["year_not_mentioned"]}, lines
        year = mentioned[0]
        if year != max(target["years"]):
            result = read_site(metered, target["url"], entry["acronym"], year, entry.get("name"), countries,
                               series_budget) or result
        if (entry.get("reference") or entry.get("listed")) and not result["milestones"]:
            # A series page that names the edition: the edition's own site,
            # or its key dates or call page, has the dates.
            names = entry.get("edition_names")
            series_page = result
            fallback = None
            for linked in edition_links(target["url"], result.get("links") or [], entry["acronym"], year, names):
                site = read_site(metered, linked, entry["acronym"], year, entry.get("name"), countries, series_budget)
                if not site or site["status"] not in (200, 304):
                    continue
                if site["milestones"]:
                    result = dict(site, edition_site=linked)
                    break
                if site["when"] and fallback is None:
                    fallback = dict(site, edition_site=linked)
            else:
                if fallback is not None:
                    result = fallback
            if not result["when"]:
                when = (edition_when(series_page["text"], entry["acronym"], year, names)
                        or edition_when(result["text"], entry["acronym"], year, names))
                if when:
                    result = dict(result, when=when, found=list(result["found"]) + ["when_edition"])
        source_id = f"{entry['slug']}-{year}"
        record = series_record(dict(target, year=year), result, fetched_at)
        lines.append(f"{source_id}: {target['url']} -> HTTP {result['status']}, "
                     f"found {', '.join(result['found']) or 'nothing'}")
        return record, {"target": source_id, "url": target["url"], "status": result["status"],
                        "found": result["found"]}, lines

    def read_gap(item):
        edition, missing = item
        result = read_site(metered, edition["homepage"], edition.get("acronym"), edition.get("year"),
                           edition.get("name"), countries, budget)
        if result is None:
            return None, None, [f"skipped: {edition['id']} (stopped before it)"]
        visit = {"target": edition["id"], "url": edition["homepage"], "status": result["status"],
                 "found": result["found"], "missing": missing}
        statuses = ", ".join(f"{page['status']}" for page in result["pages"])
        lines = [f"{edition['id']}: {edition['homepage']} -> HTTP {statuses}; missing {', '.join(missing)}; "
                 f"found {', '.join(result['found']) or 'nothing'}"]
        if result.get("other_year"):
            visit["other_year"] = result["other_year"]
            lines[0] += f"; page of {result['other_year']}, not read"
        record = None
        if edition.get("homepage_searched") and not names_edition(result.get("text"), edition):
            visit["not_edition"] = True
            lines[0] += "; searched site does not name the edition, not kept"
        elif (result["milestones"] or result["when"] or result["location"] or result.get("venues")
              or (edition.get("homepage_searched") and result["status"] == 200)):
            record = edition_record(edition, result, fetched_at)
        return record, visit, lines

    def stage(function, items):
        """Read items on the thread pool, collecting results in this thread."""
        found = []
        skipped = 0
        if not items:
            return found
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [pool.submit(function, item) for item in items]
            for future in as_completed(futures):
                record, visit, lines = future.result()
                if visit is None:
                    skipped += 1
                    continue
                for line in lines:
                    log(line)
                visits.append(visit)
                if record is not None:
                    found.append(record)
        if skipped:
            reason = "time budget" if stops["time"] else "request cap"
            log(f"stop: {reason} reached, {skipped} of {len(items)} sites not read")
        return found

    series_records = stage(read_series, targets)
    records.extend(series_records)
    done_ids = {f"{record['acronym']}-{record['year']}".lower() for record in series_records}
    # A. Gap filling of published editions.
    gaps = [item for item in gaps if f"{item[0].get('acronym')}-{item[0].get('year')}".lower() not in done_ids]
    records.extend(stage(read_gap, gaps))
    visits.sort(key=lambda visit: str(visit["target"]))
    return records, visits


def keep_earlier_records(records, path):
    """Add today's earlier records that this run did not read again.

    A run stops at the request cap, and the cache lets the next run walk
    further down the list, so one run reads only part of the sites. Records
    of other days stay in their own files, but a second run on the same day
    writes the same file. Without this, every site the first run read and
    the second one did not (or found failing this time) would vanish from
    the data until it is read again.

    Parameters
    ----------
    records
        Records of this run.
    path
        Today's ``data/raw/official/<date>.jsonl``.

    Returns
    -------
    This run's records plus each earlier record of the same file whose
    ``source_id`` this run did not produce. A record read again replaces the
    earlier one.
    """
    path = Path(path)
    fresh = {record.get("source_id") for record in records}
    kept = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                earlier = json.loads(line)
            except ValueError:
                continue
            if earlier.get("source_id") not in fresh:
                kept.append(earlier)
    return list(records) + kept


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code: 0 when at least one site answered, 1 when every
    request failed or was refused.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="download official pages and write raw records")
    fetch.add_argument("--limit", type=int, default=None, help="most sites to visit")
    fetch.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS, help="cap on network requests")
    fetch.add_argument("--editions", default=str(EDITIONS_DIR), help="folder of published editions")
    fetch.add_argument("--series", default=str(SERIES_FILE), help="Vietnam series file")
    fetch.add_argument("--no-series", action="store_true", help="skip the Vietnam series")
    fetch.add_argument("--no-editions", action="store_true", help="skip the gap filling of editions")
    fetch.add_argument("--reference", nargs="+", default=[str(path) for path in REFERENCE_FILES],
                       help="well-known series files")
    fetch.add_argument("--no-reference", action="store_true", help="skip the well-known series")
    fetch.add_argument("--series-list", default=str(SERIES_LIST), help="list of every series seen before")
    fetch.add_argument("--no-series-list", action="store_true", help="skip the next editions of listed series")
    fetch.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="sites read at the same time")
    fetch.add_argument("--time-budget", type=float, default=DEFAULT_MINUTES,
                       help="minutes after which no new request starts; finished sites are kept")
    args = parser.parse_args(argv)
    client = PoliteClient(min_delay=3.0, max_age=timedelta(days=6), timeout=25, retries=1)
    deadline = time.monotonic() + 60 * args.time_budget if args.time_budget and args.time_budget > 0 else None
    today = datetime.now(timezone.utc).date()
    fetched_at = now_iso()
    published = load_editions(args.editions)
    editions = [] if args.no_editions else published
    series = [] if args.no_series else load_series(args.series)
    reference = [] if args.no_reference else load_reference(args.reference)
    # The well-known series are compared with every published edition, also
    # when the gap filling is switched off.
    started = time.monotonic()
    stale = stale_records(OUT_DIR, today)
    print(f"read under older page rules: {len(stale['series'])} series editions, {len(stale['editions'])} editions")
    records, visits = run(client, today, editions, series, fetched_at, args.max_requests, args.limit,
                          reference=reference, published=published, workers=args.workers, deadline=deadline,
                          stale=stale,
                          listed={} if args.no_series_list else load_series_list(args.series_list),
                          found=load_json(FOUND_FILE))
    target = OUT_DIR / f"{today.isoformat()}.jsonl"
    written = keep_earlier_records(records, target)
    write_jsonl(written, target)
    run_log = OUT_DIR / "runs" / f"{today.isoformat()}.json"
    seconds = round(time.monotonic() - started)
    write_atomic(run_log, json.dumps({"fetched_at": fetched_at, "status_counts": client.summary(), "visits": visits,
                                      "seconds": seconds, "workers": args.workers},
                                     ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    summary = client.summary()
    print(f"sites visited: {len(visits)}, records: {len(records)}, kept from earlier today: "
          f"{len(written) - len(records)}, requests: {len(client.log)}, seconds: {seconds}, "
          f"status counts: {json.dumps(summary, sort_keys=True)}")
    print(f"wrote {target.relative_to(ROOT)}")
    answered = any(visit["status"] in (200, 304) for visit in visits)
    if visits and not answered:
        print("no site answered", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
