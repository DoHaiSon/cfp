"""Download ranking tables from the CORE portal, only when they are due.

Past tables never change, so they are downloaded once and kept. The current
table is checked again only when the kept copy is more than a year old. Every
download must be complete: the export is read whole, every row must belong to
the requested source, and the row count must match the count the portal shows
for that source. When any check fails nothing is written and the command ends
with an error, so a partial table is never committed.

Kept files are ``data/raw/rankings/<id>.csv``. ``manifest.json`` next to them
records, for each file, when it was downloaded, from where, how many rows it
has and its SHA-256.

Usage::

    python -m pipeline.fetch_rankings            # download what is due
    python -m pipeline.fetch_rankings --check    # only say what is due
    python -m pipeline.fetch_rankings --force ICORE2026
    python -m pipeline.fetch_rankings --probe URL ...   # report what an official source sends, keep nothing
"""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCES_FILE = ROOT / "data" / "taxonomy" / "ranking_sources.yaml"
TABLE_DIR = ROOT / "data" / "raw" / "rankings"
MANIFEST = TABLE_DIR / "manifest.json"
PORTAL = "https://portal.core.edu.au/conf-ranks/"
USER_AGENT = "Mozilla/5.0 (compatible; CFPTracker/1.0; +https://github.com/DoHaiSon/cfp)"
MAX_AGE = timedelta(days=365)
# A table with fewer rows than this is treated as cut short when the portal
# does not show its own count.
MIN_ROWS = 300
COUNT_PATTERNS = (
    re.compile(r"of\s+([\d,]+)\s+(?:results?|records?|entries|conferences)", re.I),
    re.compile(r"([\d,]+)\s+(?:results?|records?)\s+found", re.I),
    re.compile(r"Total\s*:?\s*([\d,]+)", re.I),
)


def now_utc():
    """Current time in UTC.

    Returns
    -------
    A timezone aware datetime.
    """
    return datetime.now(timezone.utc)


def load_sources(path=SOURCES_FILE):
    """Read the list of ranking sources.

    Parameters
    ----------
    path
        Path to ``ranking_sources.yaml``.

    Returns
    -------
    A list of source dicts.
    """
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or []


def load_manifest(path=MANIFEST):
    """Read the download record of the kept tables.

    Parameters
    ----------
    path
        Path to ``manifest.json``.

    Returns
    -------
    A dict from source id to its record, empty when there is no file.
    """
    if not Path(path).exists():
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle).get("tables", {})


def due_reason(source, manifest, table_dir=TABLE_DIR, now=None):
    """Say whether a source should be downloaded and why.

    Parameters
    ----------
    source
        Source dict from ``ranking_sources.yaml``.
    manifest
        Records from :func:`load_manifest`.
    table_dir
        Folder of the kept CSV files.
    now
        Time to compare with, defaults to the current time.

    Returns
    -------
    A short reason when the source is due, otherwise ``None``.
    """
    now = now or now_utc()
    path = Path(table_dir) / f"{source['id']}.csv"
    if not downloadable(source):
        return None
    if not path.exists():
        return "no kept copy"
    if source.get("refresh") != "yearly":
        return None
    record = manifest.get(source["id"]) or {}
    fetched = record.get("fetched_at")
    if not fetched:
        return "kept copy has no download date"
    age = now - datetime.fromisoformat(fetched.replace("Z", "+00:00"))
    if age > MAX_AGE:
        return f"kept copy is {age.days} days old"
    return None


def http_get(url, attempts=3):
    """Download a URL with a few tries.

    Parameters
    ----------
    url
        Address to read.
    attempts
        Number of tries before giving up.

    Returns
    -------
    The response body as text.
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/csv, text/html, */*"})
    last_error = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.read().decode("utf-8-sig", errors="replace")
        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"could not download {url}: {last_error}")


def portal_url(portal_source, export=False, page=1):
    """Address of the portal search for one source.

    Parameters
    ----------
    portal_source
        Source name on the portal, such as ``ICORE2026``.
    export
        Whether to ask for the CSV export of every row.
    page
        Page of the search results.

    Returns
    -------
    The URL.
    """
    query = {"search": "", "by": "all", "source": portal_source, "sort": "atitle", "page": str(page)}
    if export:
        query["do"] = "Export"
    return PORTAL + "?" + urllib.parse.urlencode(query)


def shown_count(page_html):
    """Number of results the portal search page says it has.

    Parameters
    ----------
    page_html
        HTML of the first page of a search.

    Returns
    -------
    The count, or ``None`` when the page does not show one.
    """
    text = re.sub(r"<[^>]+>", " ", page_html)
    for pattern in COUNT_PATTERNS:
        match = pattern.search(text)
        if match:
            return int(match.group(1).replace(",", ""))
    return None


def portal_total(portal_source, get, pause=0.5, max_pages=400):
    """Count the rows the portal holds for a source by reading its pages.

    The count shown on the first page is used when the page shows one.
    Otherwise the result pages are read one by one until a page is shorter
    than the first, and the distinct records on all pages are counted.

    Parameters
    ----------
    portal_source
        Source name on the portal.
    get
        Function that downloads a URL and returns its text.
    pause
        Seconds to wait between pages, to be gentle with the portal.
    max_pages
        Pages read at most before giving up.

    Returns
    -------
    A tuple ``(count, how)`` where ``how`` says how the count was found.
    ``count`` is ``None`` when the pages could not be read.
    """
    first_page = get(portal_url(portal_source))
    shown = shown_count(first_page)
    if shown is not None:
        return shown, "shown on the page"
    records = set(re.findall(r"conf-ranks/(\d+)/?['\"]", first_page))
    per_page = len(records)
    if not per_page:
        return None, "no result rows found on the first page"
    page = 1
    last_size = per_page
    while last_size >= per_page:
        page += 1
        if page > max_pages:
            return None, f"more than {max_pages} pages"
        if pause:
            time.sleep(pause)
        found = set(re.findall(r"conf-ranks/(\d+)/?['\"]", get(portal_url(portal_source, page=page))))
        if found and found <= records:
            # The portal repeats a page past the end instead of showing an empty one.
            break
        records |= found
        last_size = len(found)
    return len(records), f"{page} pages read"


def check_table(csv_text, portal_source, expected_count=None, previous_rows=None):
    """Check that an export is a whole table for one source.

    Parameters
    ----------
    csv_text
        Exported CSV, without a header row.
    portal_source
        Source the export was asked for.
    expected_count
        Count shown by the portal, when known.
    previous_rows
        Row count of the copy kept before, when there is one.

    Returns
    -------
    The number of rows. Raises ``ValueError`` when the table looks incomplete.
    """
    if csv_text.lstrip().lower().startswith(("<!doctype", "<html")):
        raise ValueError("the portal sent a web page instead of a CSV file")
    rows = [row for row in csv.reader(io.StringIO(csv_text)) if any(cell.strip() for cell in row)]
    if not rows:
        raise ValueError("the export is empty")
    for number, row in enumerate(rows, start=1):
        if len(row) < 5:
            raise ValueError(f"row {number} has {len(row)} columns, expected at least 5")
        if row[3].strip() != portal_source:
            raise ValueError(f"row {number} belongs to {row[3]!r}, not {portal_source}")
        if not row[1].strip():
            raise ValueError(f"row {number} has no title: {row[:6]}")
    if expected_count is not None and len(rows) != expected_count:
        raise ValueError(f"the export has {len(rows)} rows but the portal shows {expected_count}")
    if expected_count is None and len(rows) < MIN_ROWS:
        raise ValueError(f"the export has only {len(rows)} rows")
    if previous_rows and len(rows) < previous_rows * 0.9:
        raise ValueError(f"the export has {len(rows)} rows, far fewer than the {previous_rows} kept before")
    return len(rows)


def fetch_source(source, manifest, table_dir=TABLE_DIR, get=http_get):
    """Download, check and keep one ranking table.

    Parameters
    ----------
    source
        Source dict with ``id`` and ``portal``.
    manifest
        Records from :func:`load_manifest`, updated in place.
    table_dir
        Folder of the kept CSV files.
    get
        Function that downloads a URL and returns its text.

    Returns
    -------
    The new manifest record.
    """
    portal_source = source["portal"]
    expected, how = portal_total(portal_source, get)
    print(f"{source['id']}: portal count {expected} ({how})")
    export_url = portal_url(portal_source, export=True)
    csv_text = get(export_url)
    previous = (manifest.get(source["id"]) or {}).get("rows")
    rows = check_table(csv_text, portal_source, expected, previous)
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    target = table_dir / f"{source['id']}.csv"
    temporary = target.with_suffix(".csv.part")
    temporary.write_text(csv_text, encoding="utf-8")
    temporary.replace(target)
    record = {
        "fetched_at": now_utc().replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "url": export_url,
        "rows": rows,
        "portal_count": expected,
        "portal_count_from": how,
        "sha256": hashlib.sha256(csv_text.encode("utf-8")).hexdigest(),
    }
    manifest[source["id"]] = record
    return record


def probe(urls, user_agent=USER_AGENT):
    """Report what candidate official sources send, without keeping anything.

    Each address is checked against its host's robots.txt first and is not
    downloaded when robots.txt disallows it. The report gives the HTTP status,
    content type, size and SHA-256, and for a PDF or text body the number of
    lines that hold a rank label and the first such lines.

    Parameters
    ----------
    urls
        Addresses to try, each once.
    user_agent
        User agent sent with every request, the tracker's own.

    Returns
    -------
    A list of one report dict per address.
    """
    import subprocess
    import tempfile

    rank_line = re.compile(r"(?<![\w-])(A1|A2|B1|B2|B3|B4|B5|A\*|A|B|C)(?![\w-])")
    reports = []
    for url in urls:
        report = {"url": url}
        parts = urllib.parse.urlsplit(url)
        robots = urllib.robotparser.RobotFileParser()
        robots.set_url(f"{parts.scheme}://{parts.netloc}/robots.txt")
        try:
            robots.read()
            report["robots_allowed"] = robots.can_fetch(user_agent, url)
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            report["robots_allowed"] = None
            report["robots_error"] = str(error)
        if report["robots_allowed"] is False:
            reports.append(report)
            continue
        request = urllib.request.Request(url, headers={"User-Agent": user_agent})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read()
                report.update(status=response.status, final_url=response.geturl(),
                              content_type=response.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as error:
            report.update(status=error.code, error=str(error.reason))
            reports.append(report)
            continue
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            report.update(status=None, error=str(error))
            reports.append(report)
            continue
        report.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        text = ""
        if body[:5] == b"%PDF-":
            with tempfile.NamedTemporaryFile(suffix=".pdf") as handle:
                handle.write(body)
                handle.flush()
                try:
                    text = subprocess.run(["pdftotext", "-layout", handle.name, "-"], capture_output=True,
                                          text=True, timeout=120, check=False).stdout
                except (OSError, subprocess.SubprocessError) as error:
                    report["pdftotext_error"] = str(error)
        else:
            text = body.decode("utf-8", errors="replace")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        ranked = [line for line in lines if rank_line.search(line)]
        report.update(lines=len(lines), rank_lines=len(ranked), sample=ranked[:25], head=lines[:15])
        if "html" in report.get("content_type", ""):
            # Files a static page loads, so its data files can be found.
            report["loads"] = sorted(set(re.findall(r"""(?:src|href)\s*=\s*["']([^"'#]+)["']""", text)))[:80]
        reports.append(report)
    return reports


def downloadable(source):
    """Whether a source has a download configured.

    Parameters
    ----------
    source
        Source dict from ``ranking_sources.yaml``.

    Returns
    -------
    True for a CORE portal source and for a source with a ``url`` and a
    known ``format``.
    """
    return bool(source.get("portal")) or (bool(source.get("url")) and source.get("format") in PAGE_FORMATS)


def parse_conferenceranks(script_text, family):
    """Read a conferenceranks.com data file into ranking rows.

    The site keeps each table as a script that calls ``setData<Name>(...)``
    with a comment and a JSON list of conferences. Qualis rows carry a rank
    (A1 to B5); MSAR rows carry the field rating (the H-index in the
    field), which is kept as the rank.

    Parameters
    ----------
    script_text
        Text of the ``.min.js`` file.
    family
        ``Qualis`` or ``MSAR``.

    Returns
    -------
    A list of dicts with ``title``, ``acronym``, ``rank`` and, for MSAR,
    ``field``. Raises ``ValueError`` when the file is not a whole table.
    """
    if script_text.lstrip().lower().startswith(("<!doctype", "<html")):
        raise ValueError("the site sent a web page instead of the data file")
    start, end = script_text.find("["), script_text.rfind("]")
    if start < 0 or end < start:
        raise ValueError("no list of conferences in the data file")
    try:
        entries = json.loads(script_text[start:end + 1])
    except json.JSONDecodeError as error:
        raise ValueError(f"the data file is cut short or broken: {error}") from error
    rows = []
    for number, entry in enumerate(entries, start=1):
        title = " ".join(str(entry.get("name") or "").split())
        if not title:
            raise ValueError(f"entry {number} has no name: {entry}")
        acronym = " ".join(str(entry.get("abbrv") or "").split())
        if family == "MSAR":
            rank = entry.get("H")
            if rank in (None, ""):
                raise ValueError(f"entry {number} has no field rating: {entry}")
            rows.append({"title": title, "acronym": acronym, "rank": str(rank),
                         "field": " ".join(str(entry.get("category") or "").split())})
        else:
            rank = " ".join(str(entry.get("rank") or "").split())
            if not rank:
                raise ValueError(f"entry {number} has no rank: {entry}")
            rows.append({"title": title, "acronym": acronym, "rank": rank})
    return rows


PAGE_FORMATS = {"conferenceranks": parse_conferenceranks}


def fetch_page_source(source, manifest, table_dir=TABLE_DIR, get=http_get):
    """Download, check and keep a table that a web page serves as a data file.

    Parameters
    ----------
    source
        Source dict with ``id``, ``family``, ``url``, ``format`` and
        ``min_rows``.
    manifest
        Records from :func:`load_manifest`, updated in place.
    table_dir
        Folder of the kept CSV files.
    get
        Function that downloads a URL and returns its text.

    Returns
    -------
    The new manifest record.
    """
    rows = PAGE_FORMATS[source["format"]](get(source["url"]), source.get("family"))
    least = int(source.get("min_rows") or MIN_ROWS)
    if len(rows) < least:
        raise ValueError(f"the data file has only {len(rows)} rows, expected at least {least}")
    previous = (manifest.get(source["id"]) or {}).get("rows")
    if previous and len(rows) < previous * 0.9:
        raise ValueError(f"the data file has {len(rows)} rows, far fewer than the {previous} kept before")
    columns = ["title", "acronym", "rank"] + (["field"] if any("field" in row for row in rows) else [])
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    text = buffer.getvalue()
    table_dir = Path(table_dir)
    table_dir.mkdir(parents=True, exist_ok=True)
    target = table_dir / f"{source['id']}.csv"
    temporary = target.with_suffix(".csv.part")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(target)
    record = {
        "fetched_at": now_utc().replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "url": source["url"],
        "rows": len(rows),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }
    manifest[source["id"]] = record
    return record


def write_manifest(manifest, path=MANIFEST):
    """Write the download record.

    Parameters
    ----------
    manifest
        Dict from source id to record.
    path
        Path to ``manifest.json``.
    """
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"tables": dict(sorted(manifest.items()))}, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code: 0 when everything due was downloaded, 1 otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="only list what is due")
    parser.add_argument("--force", nargs="*", default=[], help="download these sources even when not due")
    parser.add_argument("--probe", nargs="+", help="only report what these official addresses send")
    args = parser.parse_args(argv)
    if args.probe:
        reports = probe(args.probe)
        print(json.dumps(reports, indent=2, ensure_ascii=False))
        return 0
    manifest = load_manifest()
    failures = []
    for source in load_sources():
        reason = "asked for" if source["id"] in args.force and downloadable(source) else due_reason(source, manifest)
        if not downloadable(source):
            print(f"{source['id']}: no download configured, kept by hand")
            continue
        if reason is None:
            print(f"{source['id']}: up to date, not downloaded")
            continue
        print(f"{source['id']}: due ({reason})")
        if args.check:
            continue
        try:
            if source.get("portal"):
                record = fetch_source(source, manifest)
                print(f"{source['id']}: kept {record['rows']} rows (portal shows {record['portal_count']})")
            else:
                record = fetch_page_source(source, manifest)
                print(f"{source['id']}: kept {record['rows']} rows from {record['url']}")
        except (RuntimeError, ValueError) as error:
            failures.append(source["id"])
            print(f"{source['id']}: FAILED, nothing written: {error}", file=sys.stderr)
    if not args.check:
        write_manifest(manifest)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
