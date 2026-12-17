"""Read upcoming deadlines from Conference Partner and write raw records.

Source name ``conferencepartner``. Conference Partner
(https://www.myhuiban.com) lists the calls for papers of about 6,000
conferences. Its terms let anyone use the data, commercial use included, with
attribution (the name and a link to each venue's page) and with list requests
no faster than one a second. For bulk use it asks to take the daily snapshot
it publishes on GitHub (https://github.com/sundou82/conference-partner-mcp,
folder ``data/``) rather than to crawl the API.

A run therefore

1. downloads ``upcoming-deadlines.json`` of the snapshot (one request). It
   holds at most about 1,000 conferences whose submission deadline has not
   passed, soonest first;
2. asks the anonymous API (``/api/conferences``, 50 requests a day per IP,
   no key) for the deadlines from the snapshot's last deadline on, at most
   ``api_max_pages`` pages of 100. A refusal (robots.txt, 429, any error) is
   logged and the snapshot alone is written;
3. writes one ``cfp.raw/1`` record per conference to
   ``data/raw/conferencepartner/<YYYY-MM-DD>.jsonl``, unless the run read far
   fewer conferences than the last file (:func:`http.snapshot_check`). Then
   nothing is written, the earlier files stay and the run ends red.

Conference Partner is an aggregator, so the normalizer treats its dates as
tentative. A record's ``source_url`` is the venue's page on myhuiban.com,
which the site shows under Sources: that is the attribution the terms ask
for. The organiser's own website is not in the anonymous data, so records
have no homepage. Conference Partner's own score (``cp_index``) is left out.

Usage::

    python -m pipeline.adapters.conferencepartner fetch [--no-api] [--limit N]
    python -m pipeline.adapters.conferencepartner convert upcoming-deadlines.json [--out file.jsonl]
"""

import argparse
import json
import re
import sys
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

from pipeline.adapters.http import PoliteClient, milestone, now_iso, raw_record, snapshot_check, write_jsonl

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "conferencepartner"
CONFIG_PATH = Path(__file__).resolve().parent / "config" / "conferencepartner.yaml"
OUT_ROOT = ROOT / "data" / "raw"
DATE_RE = re.compile(r"^((?:19|20)\d{2})-\d{2}-\d{2}$")
# Fields of a row kept in the record's ``original``; cp_index and the
# daily-moving sort weight are left out.
ORIGINAL_KEYS = ("id", "short_name", "full_name", "submission_date", "notification_date", "conference_date",
                 "location", "ccf_rank", "core_rank", "qualis_rank", "fields", "is_extended", "updated_at",
                 "detail_page")


def load_config(path=CONFIG_PATH):
    """Settings of the source from ``config/conferencepartner.yaml``.

    Parameters
    ----------
    path
        Config file.

    Returns
    -------
    The settings dict.
    """
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def text(value):
    """A row value as stripped text, or ``None`` when empty.

    Parameters
    ----------
    value
        Any JSON value.

    Returns
    -------
    The text or ``None``.
    """
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def iso_date(value):
    """A ``YYYY-MM-DD`` date of a row, or ``None``.

    Parameters
    ----------
    value
        Row value.

    Returns
    -------
    The text when it is a date in that form, otherwise ``None``.
    """
    value = text(value)
    if not value or not DATE_RE.match(value):
        return None
    try:
        date.fromisoformat(value)
    except ValueError:
        return None
    return value


def clean_acronym(value):
    """Acronym without stray quotes or punctuation at its ends.

    The source has rows such as ``ICAIE'``.

    Parameters
    ----------
    value
        ``short_name`` of a row.

    Returns
    -------
    The acronym or ``None``.
    """
    value = text(value)
    if not value:
        return None
    value = value.strip("'\"`’‘“”.,;: ")
    return value or None


def detail_page(row):
    """Address of the venue's page on myhuiban.com.

    The row's own ``detail_page`` is used when it is on myhuiban.com, so a
    changed or odd value never sends readers elsewhere.

    Parameters
    ----------
    row
        One conference of the source.

    Returns
    -------
    The address or ``None``.
    """
    given = text(row.get("detail_page"))
    if given:
        host = urllib.parse.urlsplit(given).hostname or ""
        if urllib.parse.urlsplit(given).scheme == "https" and (host == "myhuiban.com" or host.endswith(".myhuiban.com")):
            return given
    if isinstance(row.get("id"), int) or str(row.get("id") or "").isdigit():
        return f"https://www.myhuiban.com/conference/{int(row['id'])}"
    return None


def row_record(row, fetched_at, settings):
    """One raw record from one conference of the source.

    Parameters
    ----------
    row
        A dict of ``upcoming-deadlines.json`` or of an API page.
    fetched_at
        ISO time of the download.
    settings
        Source settings (``fields`` map).

    Returns
    -------
    The record, or ``None`` when the row has no id, no name or no date to
    place it in a year.
    """
    if not isinstance(row, dict):
        return None
    ident = row.get("id")
    if ident in (None, "") or not str(ident).isdigit():
        return None
    acronym = clean_acronym(row.get("short_name"))
    name = text(row.get("full_name"))
    if not acronym and not name:
        return None
    start = iso_date(row.get("conference_date"))
    submission = iso_date(row.get("submission_date"))
    notification = iso_date(row.get("notification_date"))
    anchor = start or submission
    if not anchor:
        return None
    year = int(anchor[:4])
    milestones = []
    if submission:
        label = "Submission Deadline (extended)" if row.get("is_extended") else "Submission Deadline"
        milestones.append(milestone("submission", label, submission))
    if notification:
        milestones.append(milestone("notification", "Notification", notification))
    labels = settings.get("fields") or {}
    topics = []
    for slug in row.get("fields") or []:
        label = labels.get(str(slug).strip().lower())
        if label and label not in topics:
            topics.append(label)
    ranks = {key: text(row.get(key)) for key in ("ccf_rank", "core_rank", "qualis_rank") if text(row.get(key))}
    title = " ".join(part for part in (acronym, str(year)) if part)
    return raw_record(
        SOURCE, f"{int(ident)}-{year}", fetched_at,
        source_url=detail_page(row),
        title=title,
        acronym=acronym,
        year=year,
        name=name,
        location=text(row.get("location")),
        start=start,
        milestones=milestones,
        topics=topics,
        original={key: row.get(key) for key in ORIGINAL_KEYS if key in row},
        series_id=int(ident),
        listed_ranks=ranks or None,
        updated_at=text(row.get("updated_at")),
        attribution="Conference Partner (myhuiban.com)",
    )


def rows_to_records(rows, fetched_at, settings):
    """Records of several rows, one per conference id and year.

    A later row replaces an earlier one of the same id and year, so rows of
    the API, read after the snapshot, win.

    Parameters
    ----------
    rows
        Row dicts in reading order.
    fetched_at
        ISO time of the download.
    settings
        Source settings.

    Returns
    -------
    A tuple ``(records, skipped)``.
    """
    by_id = {}
    skipped = 0
    for row in rows:
        record = row_record(row, fetched_at, settings)
        if record is None:
            skipped += 1
            continue
        by_id[record["source_id"]] = record
    return list(by_id.values()), skipped


def snapshot_rows(payload):
    """The conference rows of ``upcoming-deadlines.json``.

    Parameters
    ----------
    payload
        Parsed JSON.

    Returns
    -------
    A tuple ``(rows, generated_at)``.

    Raises
    ------
    ValueError
        When the file does not have the documented shape.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("conferences"), list):
        raise ValueError("no 'conferences' list in the snapshot")
    return payload["conferences"], payload.get("generated_at")


def read_snapshot(client, settings):
    """Download and read the snapshot.

    Parameters
    ----------
    client
        :class:`PoliteClient`.
    settings
        Source settings (``snapshot_url``, ``min_snapshot_rows``).

    Returns
    -------
    A tuple ``(rows, info)``; ``rows`` is empty when the snapshot cannot be
    used and ``info`` says why.
    """
    url = settings["snapshot_url"]
    response = client.get(url, headers={"Accept": "application/json"})
    if not response.ok:
        return [], f"snapshot HTTP {response.status}: {response.error or 'no body'}"
    try:
        rows, generated_at = snapshot_rows(response.json())
    except ValueError as error:
        return [], f"snapshot unreadable: {error}"
    minimum = int(settings.get("min_snapshot_rows", 50))
    if len(rows) < minimum:
        return [], f"snapshot has {len(rows)} rows, fewer than {minimum}"
    return rows, f"snapshot {len(rows)} rows, generated {generated_at}"


def api_url(settings, start, page):
    """Address of one API search page.

    Parameters
    ----------
    settings
        Source settings (``api_url``, ``api_per_page``).
    start
        First submission date asked, ``YYYY-MM-DD``.
    page
        Page number from 1.

    Returns
    -------
    The address.
    """
    query = urllib.parse.urlencode({"submission_date_start": start, "page": page,
                                    "per_page": int(settings.get("api_per_page", 100))})
    return f"{settings['api_url']}?{query}"


def read_api(client, settings, start, max_pages=None):
    """Conferences with a deadline on or after ``start`` from the API.

    Stops at the last page, at ``max_pages`` requests, or at the first
    refusal or error; rows read before stay.

    Parameters
    ----------
    client
        :class:`PoliteClient` (with its delay of at least one second).
    settings
        Source settings.
    start
        First submission date asked, ``YYYY-MM-DD``.
    max_pages
        Request budget, ``api_max_pages`` by default.

    Returns
    -------
    A tuple ``(rows, info)``.
    """
    budget = int(settings.get("api_max_pages", 10) if max_pages is None else max_pages)
    rows = []
    page = 1
    while page <= budget:
        url = api_url(settings, start, page)
        response = client.get(url, headers={"Accept": "application/json"})
        if not response.ok:
            return rows, f"API stopped at page {page}: HTTP {response.status} {response.error or ''}".strip()
        try:
            payload = response.json()
        except ValueError:
            return rows, f"API page {page} is not JSON"
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(payload, dict) or payload.get("code") not in (200, None) or not isinstance(data, dict):
            message = payload.get("message") if isinstance(payload, dict) else None
            return rows, f"API page {page} refused: {message or 'unexpected answer'}"
        found = data.get("conferences")
        if not isinstance(found, list):
            return rows, f"API page {page} has no conferences list"
        rows.extend(found)
        pagination = data.get("pagination") or {}
        total_pages = pagination.get("total_pages")
        if not found or (isinstance(total_pages, int) and page >= total_pages):
            return rows, f"API {len(rows)} rows in {page} pages, complete"
        page += 1
    return rows, f"API {len(rows)} rows, stopped at the budget of {budget} pages"


def last_deadline(rows):
    """Latest submission date among rows, ``YYYY-MM-DD``, or ``None``."""
    dates = [iso_date(row.get("submission_date")) for row in rows if isinstance(row, dict)]
    dates = [value for value in dates if value]
    return max(dates) if dates else None


def fetch(settings, client=None, api_client=None, out_root=OUT_ROOT, use_api=True, limit=None, today=None):
    """Read the snapshot and the API and write the day's raw file.

    Parameters
    ----------
    settings
        Source settings.
    client
        Client for the snapshot; one with the shared cache by default.
    api_client
        Client for the API; one with a delay of ``min_delay_seconds`` and no
        cache by default.
    out_root
        Folder that holds ``conferencepartner/<YYYY-MM-DD>.jsonl``.
    use_api
        Whether to ask the API after the snapshot.
    limit
        Write at most this many records, for trials (no size check).
    today
        Date of the run, for tests.

    Returns
    -------
    A dict with ``path`` (``None`` when nothing was written), ``records``,
    ``skipped``, ``log`` (lines for the run log) and ``error``.
    """
    client = client or PoliteClient()
    today = today or datetime.now(timezone.utc).date()
    log = []
    rows, info = read_snapshot(client, settings)
    log.append(info)
    if use_api:
        api_client = api_client or PoliteClient(cache_dir=None, min_delay=float(settings.get("min_delay_seconds", 2)),
                                                retries=1)
        # The snapshot is cut after its first ~1,000 deadlines. Ask for the
        # rest; with no snapshot, ask from today.
        start = last_deadline(rows) or today.isoformat()
        start = max(start, today.isoformat())
        api_rows, api_info = read_api(api_client, settings, start)
        log.append(api_info)
        rows = rows + api_rows
    result = {"path": None, "records": 0, "skipped": 0, "log": log, "error": None}
    if not rows:
        result["error"] = "nothing read from the snapshot or the API"
        return result
    fetched_at = now_iso()
    records, skipped = rows_to_records(rows, fetched_at, settings)
    result["skipped"] = skipped
    if not records:
        result["error"] = f"no conference could be read ({skipped} rows); has the format changed?"
        return result
    if limit:
        records = sorted(records, key=lambda record: record["source_id"])[:limit]
    path = Path(out_root) / SOURCE / f"{fetched_at[:10]}.jsonl"
    problem = None if limit else snapshot_check(records, path)
    if problem:
        result["error"] = f"not written, {problem}"
        return result
    write_jsonl(records, path)
    result.update(path=str(path), records=len(records))
    return result


def convert_file(path, settings, out=None):
    """Turn a downloaded ``upcoming-deadlines.json`` into raw records.

    Parameters
    ----------
    path
        Snapshot file.
    settings
        Source settings.
    out
        JSONL file to write; standard output when ``None``.

    Returns
    -------
    Process exit code.
    """
    rows, _ = snapshot_rows(json.loads(Path(path).read_text(encoding="utf-8")))
    records, skipped = rows_to_records(rows, now_iso(), settings)
    if out:
        write_jsonl(records, out)
    else:
        for record in sorted(records, key=lambda item: item["source_id"]):
            print(json.dumps(record, ensure_ascii=False, sort_keys=True))
    print(f"{len(records)} records, {skipped} rows skipped", file=sys.stderr)
    return 0 if records else 1


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code: 0 when a file was written.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("fetch", help="download and write data/raw/conferencepartner/<date>.jsonl")
    run.add_argument("--no-api", action="store_true", help="read the snapshot only")
    run.add_argument("--limit", type=int, default=None, help="write at most N records, for trials")
    local = commands.add_parser("convert", help="convert a downloaded upcoming-deadlines.json")
    local.add_argument("path")
    local.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    settings = load_config()
    if args.command == "convert":
        return convert_file(args.path, settings, args.out)
    result = fetch(settings, use_api=not args.no_api, limit=args.limit)
    for line in result["log"]:
        print(f"{SOURCE}: {line}")
    if result["path"]:
        print(f"{SOURCE}: {result['records']} records, {result['skipped']} rows skipped -> {result['path']}")
        return 0
    print(f"{SOURCE}: FAILED: {result['error']}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
