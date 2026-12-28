"""Read upcoming conferences from EAI and write raw records.

Source name ``eai``. EAI (https://eai.eu/upcoming-conferences/) lists upcoming
conferences organized by the European Alliance for Innovation, each linking to
its own official conference page on ``*.eai-conferences.org``.

A run

1. downloads ``https://eai.eu/upcoming-conferences/`` and parses the visible
   conference cards (skipping containers hidden across desktop, tablet and
   mobile, which Elementor uses for retired listings),
2. downloads each conference's page concurrently through :class:`PoliteClient`
   and extracts its Important dates (or top Deadlines summary) while skipping
   hidden 2024 template tracks,
3. writes one ``cfp.raw/1`` record per conference to
   ``data/raw/eai/<YYYY-MM-DD>.jsonl``, unless the run read far fewer
   conferences than the last file (:func:`http.snapshot_check`).

Usage::

    python -m pipeline.adapters.eai fetch [--limit N] [--no-pages]
    python -m pipeline.adapters.eai convert listing.html [--out file.jsonl]
"""

import argparse
import concurrent.futures
import json
import re
import sys
import urllib.parse
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import yaml

from pipeline.adapters.http import (
    PoliteClient,
    load_previous_records,
    milestone,
    now_iso,
    raw_record,
    snapshot_check,
    write_jsonl,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "eai"
CONFIG_PATH = Path(__file__).resolve().parent / "config" / "eai.yaml"
OUT_ROOT = ROOT / "data" / "raw"

HIDDEN_CLASSES = frozenset({
    "elementor-hidden-desktop",
    "elementor-hidden-tablet",
    "elementor-hidden-mobile",
})
YEAR_RE = re.compile(r"\b(20\d{2})\b")
URL_YEAR_RE = re.compile(r"/(20\d{2})(?:/|$)")
TRAILING_ACRONYM_RE = re.compile(r"\s*\(([^()]+)\)\s*$")
TITLE_ACRONYM_RE = re.compile(r"^EAI\s+(.+?)\s+(20\d{2})\s*[–—-]\s*(.+)$", re.IGNORECASE)
CYCLE_RE = re.compile(r"^(?:Cycle|Round)\s+\d+$", re.IGNORECASE)
MONTH_RE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December"
    r"|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\b",
    re.IGNORECASE,
)
SLUG_RE = re.compile(r"[^a-z0-9]+")

STATUS_LINES = frozenset({
    "submission open",
    "submission closed",
    "submissions open",
    "submissions closed",
    "open",
    "closed",
})
PLACEHOLDER_DATES = frozenset({"tba", "tbd", "n/a", "to be announced", "-", "—", "–"})
STOP_HEADINGS = (
    "venue",
    "workshop",
    "call for workshop",
    "organizing committee",
    "organising committee",
    "topics",
    "keynote",
    "faq",
    "indexed in",
    "proceedings",
    "register",
    "registration",
    "sponsor",
    "about",
    "see what you can do",
    "meet the full committee",
    "committee",
)


def load_config(path=CONFIG_PATH):
    """Settings of the source from ``config/eai.yaml``.

    Parameters
    ----------
    path
        Config file.

    Returns
    -------
    The settings dict.
    """
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def clean_text(value):
    """Strip zero-width characters and collapse whitespace."""
    if value is None:
        return ""
    cleaned = str(value).replace("\u200b", "").replace("\ufeff", "")
    return " ".join(cleaned.split())


def is_hidden_all(class_attr):
    """True when Elementor hides an element on desktop, tablet and mobile."""
    if not class_attr:
        return False
    return HIDDEN_CLASSES.issubset(set(class_attr.split()))


def normalize_url(href):
    """Normalize a conference URL, or return ``None`` when invalid."""
    if not href:
        return None
    raw = href.strip()
    if not raw or raw.startswith("#"):
        return None
    # Handle accidental doubled URL typos such as "https://a/https://a/".
    second = raw.find("http", 7)
    if second != -1 and raw[second:].startswith(("http://", "https://")):
        raw = raw[:second]
    parts = urllib.parse.urlsplit(raw)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    scheme = parts.scheme
    if scheme == "http" and parts.hostname and parts.hostname.lower().endswith(".eai-conferences.org"):
        scheme = "https"
    return urllib.parse.urlunsplit((scheme, parts.netloc, parts.path or "/", parts.query, ""))


def extract_year(url, when, title):
    """Extract a 4-digit year from the URL path, date range or title."""
    for source, pattern in ((url, URL_YEAR_RE), (when, YEAR_RE), (title, YEAR_RE)):
        if not source:
            continue
        match = pattern.search(source)
        if match:
            return int(match.group(1))
    return None


def extract_acronym_and_name(title):
    """Split a trailing parenthesized acronym from a listing title."""
    cleaned = clean_text(title)
    if not cleaned:
        return None, None
    match = TRAILING_ACRONYM_RE.search(cleaned)
    if not match:
        return None, cleaned
    inner = clean_text(match.group(1))
    # Remove leading "EAI " and trailing year from the acronym inside parens.
    acr = re.sub(r"^EAI\s+", "", inner, flags=re.IGNORECASE)
    acr = re.sub(r"\s+(?:19|20)\d{2}$", "", acr).strip()
    name = cleaned[:match.start()].strip()
    return (acr or None), (name or cleaned)


def make_source_id(url, year, title):
    """Build a stable ``source_id`` such as ``mobiquitous-2027``."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if host.endswith(".eai-conferences.org"):
        sub = host[:-len(".eai-conferences.org")].split(".")[0]
    else:
        sub = SLUG_RE.sub("-", clean_text(title).lower()).strip("-")[:40]
    sub = sub or "eai"
    return f"{sub}-{year}" if year else sub


class _ListingParser(HTMLParser):
    """Extract visible Elementor conference cards from the EAI listing page."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.skip_depth = 0
        self.in_script = 0
        self.cards = []
        self.current_card = None
        self.card_depth = None
        self.cur_href = None
        self.in_heading = False
        self.heading_buf = []
        self.item_icon = None
        self.in_li = False
        self.li_buf = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        cls = attr_map.get("class", "")
        if tag in ("script", "style"):
            self.in_script += 1
            return
        if self.in_script:
            return
        hidden = is_hidden_all(cls)
        if hidden:
            self.skip_depth += 1
        self.stack.append((tag, hidden))
        if self.skip_depth:
            return
        classes = set(cls.split())
        if tag == "div" and {"e-grid", "e-con"}.issubset(classes) and self.current_card is None:
            self.current_card = {
                "headings": [],
                "texts": [],
                "when": None,
                "location": None,
                "links": [],
            }
            self.card_depth = len(self.stack)
        if self.current_card is not None:
            if tag == "a" and attr_map.get("href"):
                self.cur_href = attr_map["href"]
            if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                self.in_heading = True
                self.heading_buf = []
            if tag == "li":
                self.in_li = True
                self.item_icon = None
                self.li_buf = []
            if tag == "i" and self.in_li:
                if "fa-calendar" in cls:
                    self.item_icon = "when"
                elif "fa-map" in cls:
                    self.item_icon = "location"

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.in_script = max(0, self.in_script - 1)
            return
        if self.in_script:
            return
        if self.current_card is not None and not self.skip_depth:
            if tag == "a":
                self.cur_href = None
            if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.in_heading:
                text = clean_text("".join(self.heading_buf))
                if text:
                    self.current_card["headings"].append(text)
                self.in_heading = False
                self.heading_buf = []
            if tag == "li" and self.in_li:
                text = clean_text("".join(self.li_buf))
                if text:
                    if self.item_icon == "when" and not self.current_card["when"]:
                        self.current_card["when"] = text
                    elif self.item_icon == "location" and not self.current_card["location"]:
                        self.current_card["location"] = text
                self.in_li = False
                self.item_icon = None
                self.li_buf = []
        if self.stack:
            _, hidden = self.stack.pop()
            if self.current_card is not None and len(self.stack) < self.card_depth:
                if self.current_card["links"]:
                    self.cards.append(self.current_card)
                self.current_card = None
                self.card_depth = None
            if hidden:
                self.skip_depth = max(0, self.skip_depth - 1)

    def handle_data(self, data):
        if self.in_script or self.skip_depth or self.current_card is None:
            return
        if self.in_heading:
            self.heading_buf.append(data)
        if self.in_li:
            self.li_buf.append(data)
        text = clean_text(data)
        if not text:
            return
        self.current_card["texts"].append(text)
        if self.cur_href and "learn more" in text.lower():
            self.current_card["links"].append(self.cur_href)


def parse_listing(html_text):
    """Parse visible conference cards from ``https://eai.eu/upcoming-conferences/``.

    Parameters
    ----------
    html_text
        HTML content of the EAI upcoming conferences page.

    Returns
    -------
    List of normalized card dicts, deduplicated by ``source_id``.
    """
    parser = _ListingParser()
    parser.feed(html_text)
    cards = []
    seen_ids = set()
    for raw_card in parser.cards:
        url = None
        for href in raw_card["links"]:
            url = normalize_url(href)
            if url:
                break
        if not url:
            continue
        title = raw_card["headings"][0] if raw_card["headings"] else (
            raw_card["texts"][0] if raw_card["texts"] else None
        )
        if not title:
            continue
        when = raw_card["when"]
        location = raw_card["location"]
        if not when or not location:
            non_link_texts = [
                t for t in raw_card["texts"]
                if t != title and "learn more" not in t.lower()
            ]
            for item in non_link_texts:
                if not when and MONTH_RE.search(item) and YEAR_RE.search(item):
                    when = item
                elif not location and item != when:
                    location = item
        year = extract_year(url, when, title)
        acronym, name = extract_acronym_and_name(title)
        source_id = make_source_id(url, year, title)
        if source_id in seen_ids:
            continue
        seen_ids.add(source_id)
        cards.append({
            "source_id": source_id,
            "url": url,
            "title": title,
            "name": name,
            "acronym": acronym,
            "year": year,
            "when": when,
            "location": location,
        })
    return cards


class _VisibleTextParser(HTMLParser):
    """Collect visible text lines and ``<title>`` from an EAI conference page."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.skip_depth = 0
        self.in_script = 0
        self.in_title = False
        self.title_buf = []
        self.lines = []
        self.cur = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        cls = attr_map.get("class", "")
        if tag == "title":
            self.in_title = True
            return
        if tag in ("script", "style"):
            self.in_script += 1
            return
        if self.in_script:
            return
        hidden = is_hidden_all(cls)
        if hidden:
            self.skip_depth += 1
        self.stack.append((tag, hidden))
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr"):
            self.flush()

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
            return
        if tag in ("script", "style"):
            self.in_script = max(0, self.in_script - 1)
            return
        if self.in_script:
            return
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"):
            self.flush()
        if self.stack:
            _, hidden = self.stack.pop()
            if hidden:
                self.skip_depth = max(0, self.skip_depth - 1)

    def flush(self):
        text = clean_text("".join(self.cur))
        if text:
            self.lines.append(text)
        self.cur = []

    def handle_data(self, data):
        if self.in_title:
            self.title_buf.append(data)
            return
        if self.in_script or self.skip_depth:
            return
        self.cur.append(data)


def _classify_deadline_label(label):
    """Map an EAI deadline label to ``(milestone_type, clean_label)`` or ``None``."""
    low = label.lower().strip().rstrip(":")
    if "workshop" in low:
        return None
    if low in ("abstract submission deadline", "abstract deadline"):
        return "abstract", label.strip().rstrip(":")
    if low in ("full paper submission deadline", "full paper deadline", "submission deadline"):
        return "submission", label.strip().rstrip(":")
    if low in ("notification deadline", "notification of acceptance"):
        return "notification", label.strip().rstrip(":")
    if low in ("camera-ready deadline", "camera ready deadline"):
        return "camera_ready", label.strip().rstrip(":")
    return None


def _is_usable_date(value):
    """True when a date string is not a TBA placeholder and contains a year."""
    if not value:
        return False
    low = value.strip().lower()
    if low in PLACEHOLDER_DATES:
        return False
    return bool(YEAR_RE.search(value))


def _is_stop_heading(line):
    """True when a visible line starts an unrelated section after deadlines."""
    low = line.lower().strip()
    if len(low) > 80:
        return False
    return any(low == h or low.startswith(h + " ") or low.startswith(h + ":") for h in STOP_HEADINGS)


def _scan_milestones(lines, start_idx, timezone_name):
    """Scan a deadline block starting at ``start_idx`` for milestones."""
    found = []
    seen = set()
    track = "main"
    i = start_idx
    while i < len(lines):
        line = lines[i]
        if i > start_idx and _is_stop_heading(line):
            break
        if CYCLE_RE.match(line):
            track = line
            i += 1
            continue
        classified = _classify_deadline_label(line)
        if classified:
            m_type, m_label = classified
            j = i + 1
            while j < len(lines) and j <= i + 2:
                candidate = lines[j]
                if candidate.lower() in STATUS_LINES:
                    j += 1
                    continue
                if _is_usable_date(candidate):
                    key = (track, m_type, candidate)
                    if key not in seen:
                        seen.add(key)
                        found.append(
                            milestone(
                                m_type,
                                m_label,
                                candidate,
                                track=track,
                                timezone_name=timezone_name,
                            )
                        )
                    i = j
                break
        i += 1
    return found


def parse_conference_page(html_text):
    """Extract milestones, timezone and fallback acronym from an EAI conference page.

    Parameters
    ----------
    html_text
        HTML of a single ``*.eai-conferences.org/<year>/`` page.

    Returns
    -------
    Dict with ``milestones``, ``timezone``, and ``page_acronym``.
    """
    parser = _VisibleTextParser()
    parser.feed(html_text)
    parser.flush()
    lines = parser.lines
    title = clean_text("".join(parser.title_buf))

    page_acronym = None
    title_match = TITLE_ACRONYM_RE.match(title)
    if title_match:
        page_acronym = clean_text(title_match.group(1)) or None

    timezone_name = None
    for line in lines:
        low = line.lower()
        if "anywhere on earth" in low or "utc-12" in low or "utc−12" in low:
            timezone_name = "AoE"
            break

    milestones = []
    # Primary: the "Important dates" section (which includes Cycle 1 / Cycle 2).
    for idx, line in enumerate(lines):
        if line.lower() == "important dates":
            milestones = _scan_milestones(lines, idx + 1, timezone_name)
            if milestones:
                break
            # Even if empty (e.g. TBA), stop after checking the section.
            break

    # Fallback: top summary block ("Deadlines" or "Key Deadlines").
    if not milestones:
        for idx, line in enumerate(lines):
            if line.lower() in ("deadlines", "key deadlines"):
                milestones = _scan_milestones(lines, idx + 1, timezone_name)
                if milestones:
                    break

    return {
        "milestones": milestones,
        "timezone": timezone_name,
        "page_acronym": page_acronym,
    }


def build_record(card, page_info, fetched_at):
    """Build one ``cfp.raw/1`` record from a listing card and optional page info."""
    acronym = card.get("acronym")
    if not acronym and page_info and page_info.get("page_acronym"):
        acronym = page_info["page_acronym"]
    milestones = page_info.get("milestones", []) if page_info else []
    original = {
        "title": card.get("title"),
        "when": card.get("when"),
        "location": card.get("location"),
        "url": card.get("url"),
    }
    return raw_record(
        SOURCE,
        card["source_id"],
        fetched_at,
        source_url=card["url"],
        homepage=card["url"],
        title=card.get("title"),
        name=card.get("name"),
        acronym=acronym,
        year=card.get("year"),
        location=card.get("location"),
        when=card.get("when"),
        milestones=milestones,
        publisher="EAI",
        original=original,
    )


def fetch(settings, client=None, out_root=OUT_ROOT, limit=None, fetch_pages=True):
    """Download the EAI listing and conference pages and write the raw JSONL file.

    Parameters
    ----------
    settings
        Source settings from ``config/eai.yaml``.
    client
        Shared :class:`PoliteClient` instance, created by default.
    out_root
        Folder that holds ``eai/<YYYY-MM-DD>.jsonl``.
    limit
        Write at most this many records, for trials (skips minimum checks).
    fetch_pages
        Whether to fetch each conference page for milestones.

    Returns
    -------
    Dict with ``path``, ``records``, ``skipped``, ``log`` and ``error``.
    """
    min_delay = float(settings.get("min_delay_seconds", 2))
    client = client or PoliteClient(min_delay=min_delay)
    list_url = settings["list_url"]
    min_conferences = int(settings.get("min_conferences", 10))
    max_workers = int(settings.get("max_workers", 4))

    log = []
    result = {"path": None, "records": 0, "skipped": 0, "log": log, "error": None}

    response = client.get(list_url)
    if not response.ok:
        result["error"] = f"listing {list_url} failed: {response.error or response.status}"
        log.append(result["error"])
        return result

    cards = parse_listing(response.text)
    log.append(f"listing {list_url} -> {len(cards)} conferences")
    if limit:
        cards = cards[:limit]
    elif len(cards) < min_conferences:
        result["error"] = f"only {len(cards)} conferences read, below min_conferences={min_conferences}"
        return result

    page_info_by_id = {}
    if fetch_pages and cards:
        def _load_page(card):
            ans = client.get(card["url"])
            if not ans.ok:
                return card["source_id"], None, f"{card['source_id']} ({card['url']}): {ans.error or ans.status}"
            return card["source_id"], parse_conference_page(ans.text), None

        ok_pages = 0
        failed_pages = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            for sid, info, err in pool.map(_load_page, cards):
                if info is not None:
                    page_info_by_id[sid] = info
                    ok_pages += 1
                else:
                    failed_pages += 1
                    log.append(f"page failed: {err}")
        log.append(f"conference pages: {ok_pages} ok, {failed_pages} failed")

    fetched_at = now_iso()
    path = Path(out_root) / SOURCE / f"{fetched_at[:10]}.jsonl"
    previous = load_previous_records(path)
    records = []
    kept_previous = 0
    for card in cards:
        sid = card["source_id"]
        if fetch_pages and sid not in page_info_by_id and sid in previous:
            records.append(previous[sid])
            kept_previous += 1
        else:
            records.append(build_record(card, page_info_by_id.get(sid), fetched_at))
    if kept_previous:
        log.append(f"kept {kept_previous} previous records for failed pages")
    if not records:
        result["error"] = "no records built"
        return result

    problem = None if limit else snapshot_check(records, path)
    if problem:
        result["error"] = f"not written, {problem}"
        return result

    write_jsonl(records, path)
    result.update(path=str(path), records=len(records))
    return result


def convert_file(path, out=None):
    """Turn a downloaded EAI listing HTML file into raw records."""
    html_text = Path(path).read_text(encoding="utf-8")
    cards = parse_listing(html_text)
    fetched_at = now_iso()
    records = [build_record(card, None, fetched_at) for card in cards]
    if out:
        write_jsonl(records, out)
    else:
        for record in sorted(records, key=lambda item: item["source_id"]):
            print(json.dumps(record, ensure_ascii=False, sort_keys=True))
    print(f"{len(records)} records", file=sys.stderr)
    return 0 if records else 1


def main(argv=None):
    """Command line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("fetch", help="download and write data/raw/eai/<date>.jsonl")
    run.add_argument("--limit", type=int, default=None, help="write at most N records, for trials")
    run.add_argument("--no-pages", action="store_true", help="skip fetching individual conference pages")
    local = commands.add_parser("convert", help="convert a downloaded listing HTML file")
    local.add_argument("path")
    local.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    settings = load_config()
    if args.command == "convert":
        return convert_file(args.path, args.out)
    result = fetch(settings, limit=args.limit, fetch_pages=not args.no_pages)
    for line in result["log"]:
        print(f"{SOURCE}: {line}")
    if result["path"]:
        print(f"{SOURCE}: {result['records']} records -> {result['path']}")
        return 0
    print(f"{SOURCE}: FAILED: {result['error']}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
