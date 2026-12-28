"""Polite HTTP downloads shared by the source fetchers.

Every fetcher downloads through :class:`PoliteClient`, which

- sends one honest User-Agent that names the project, never a browser's,
- reads each host's ``robots.txt`` once and refuses paths it disallows,
- waits between two requests to the same host, at least the host's
  ``Crawl-delay`` when it gives one,
- keeps a cache on disk with ``ETag`` and ``Last-Modified`` so an unchanged
  page costs one small conditional request, and a page fetched less than
  ``max_age`` ago costs none,
- retries only on network errors and 5xx answers, with a growing pause,
- can be shared by many threads: requests to different hosts run at the
  same time, while one host gets one request at a time with its pause.

A refused or failed request is returned as a :class:`Response` with its real
status code. Fetchers report it and go on. They never retry a 403 or a 429
with other headers or another route.
"""

import hashlib
import http.client
import json
import os
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path

USER_AGENT = "CFPTracker/1.0 (+https://github.com/DoHaiSon/cfp)"
ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "data" / "cache" / "http"


# Characters left as they are in a path or query: the reserved ones and "%",
# so an address that is already encoded is not encoded twice.
PATH_SAFE = "/%:@!$&'()*+,;=~-._"
QUERY_SAFE = PATH_SAFE + "?"


def clean_url(url):
    """Encode the characters an HTTP request line cannot carry.

    Links on conference sites are often written as typed, for example
    ``Call For Papers.html``. Browsers encode the spaces and non-ASCII letters
    before they ask, so this does the same.

    Parameters
    ----------
    url
        Address as found on a page.

    Returns
    -------
    The same address with spaces, control characters and non-ASCII letters
    in its path and query percent-encoded. The host is left as it is.
    """
    parts = urllib.parse.urlsplit(url.strip())
    path = urllib.parse.quote(parts.path, safe=PATH_SAFE)
    query = urllib.parse.quote(parts.query, safe=QUERY_SAFE)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, query, ""))


class Response:
    """Result of one download.

    Parameters
    ----------
    url
        Requested address.
    status
        HTTP status code, ``0`` for a network error and ``-1`` when
        ``robots.txt`` disallows the address.
    text
        Body as text, empty when there is none.
    from_cache
        True when the body comes from the cache without a download.
    error
        Short description of a failure, or ``None``.
    """

    def __init__(self, url, status, text="", from_cache=False, error=None):
        self.url = url
        self.status = status
        self.text = text
        self.from_cache = from_cache
        self.error = error

    @property
    def ok(self):
        """True for a usable body."""
        return self.status == 200 or (self.status == 304 and bool(self.text))

    def json(self):
        """Body parsed as JSON."""
        return json.loads(self.text)


class PoliteClient:
    """HTTP client that follows robots.txt, waits between requests and caches.

    Parameters
    ----------
    cache_dir
        Folder for cached bodies and validators. ``None`` turns the cache off.
    min_delay
        Seconds to wait between two requests to the same host when its
        ``robots.txt`` gives no ``Crawl-delay``.
    max_age
        A cached page younger than this is used without any request.
    timeout
        Seconds before a request is given up.
    retries
        Extra tries after a network error or a 5xx answer.
    sleep
        Function used to wait, replaced in tests.
    opener
        Function ``(request, timeout) -> response`` used to download,
        replaced in tests. Defaults to ``urllib.request.urlopen``.
    """

    def __init__(self, cache_dir=CACHE_DIR, min_delay=2.0, max_age=timedelta(hours=20),
                 timeout=60, retries=2, sleep=time.sleep, opener=None):
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.min_delay = min_delay
        self.max_age = max_age
        self.timeout = timeout
        self.retries = retries
        self.sleep = sleep
        self.opener = opener or urllib.request.urlopen
        self.robots = {}
        self.last_request = {}
        self.log = []
        self._host_locks = {}
        self._locks_guard = threading.Lock()

    def _host(self, url):
        parts = urllib.parse.urlsplit(url)
        return f"{parts.scheme}://{parts.netloc}"

    def _host_lock(self, url):
        """Lock that keeps one request at a time on the URL's host.

        Re-entrant, because reading robots.txt is a request to the same host
        made while the host's lock is held.
        """
        try:
            host = self._host(url).lower()
        except ValueError:
            host = url
        with self._locks_guard:
            lock = self._host_locks.get(host)
            if lock is None:
                lock = self._host_locks[host] = threading.RLock()
        return lock

    def _robots(self, url):
        """Parsed robots.txt of the URL's host, downloaded once per run."""
        host = self._host(url)
        if host not in self.robots:
            parser = urllib.robotparser.RobotFileParser()
            response = self._download(host + "/robots.txt", {}, check_robots=False)
            if response.status == 200:
                parser.parse(response.text.splitlines())
            elif response.status in (401, 403):
                parser.disallow_all = True
            else:
                parser.allow_all = True
            self.robots[host] = parser
        return self.robots[host]

    def allowed(self, url):
        """Whether robots.txt lets this client fetch the URL.

        Parameters
        ----------
        url
            Address to check.

        Returns
        -------
        True when the address may be fetched.
        """
        with self._host_lock(url):
            return self._robots(url).can_fetch(USER_AGENT, url)

    def _delay_for(self, url):
        host = self._host(url)
        parser = self.robots.get(host)
        delay = None
        if parser is not None:
            try:
                delay = parser.crawl_delay(USER_AGENT)
            except AttributeError:
                delay = None
        return max(float(delay or 0), self.min_delay)

    def _wait(self, url):
        host = self._host(url)
        last = self.last_request.get(host)
        if last is not None:
            pause = self._delay_for(url) - (time.monotonic() - last)
            if pause > 0:
                self.sleep(pause)
        self.last_request[host] = time.monotonic()

    def _cache_paths(self, url):
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]
        return self.cache_dir / f"{key}.body", self.cache_dir / f"{key}.json"

    def _download(self, url, headers, check_robots=True):
        url = clean_url(url)
        if check_robots and not self.allowed(url):
            return Response(url, -1, error="disallowed by robots.txt")
        request_headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
        request_headers.update(headers)
        attempt = 0
        while True:
            self._wait(url)
            try:
                request = urllib.request.Request(url, headers=request_headers)
                with self.opener(request, timeout=self.timeout) as answer:
                    raw = answer.read()
                    charset = answer.headers.get_content_charset() or "utf-8"
                    result = Response(url, answer.status, raw.decode(charset, errors="replace"))
                    result.headers = dict(answer.headers.items())
            except urllib.error.HTTPError as error:
                result = Response(url, error.code, error=f"HTTP {error.code}")
                result.headers = dict(error.headers.items()) if error.headers else {}
            except (http.client.InvalidURL, ValueError) as error:
                # A malformed address will not get better on a retry.
                result = Response(url, -1, error=f"bad address: {str(error)[:160]}")
                result.headers = {}
                self.log.append((url, result.status))
                return result
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                result = Response(url, 0, error=str(error)[:200])
                result.headers = {}
            retry = result.status == 0 or result.status >= 500
            if not retry or attempt >= self.retries:
                self.log.append((url, result.status))
                return result
            attempt += 1
            self.sleep(10 * attempt)

    def get(self, url, headers=None, max_age=None):
        """Download a page, using the cache when it can.

        Parameters
        ----------
        url
            Address to download.
        headers
            Extra request headers, for example ``Accept``.
        max_age
            Overrides the client's ``max_age`` for this call.

        Returns
        -------
        A :class:`Response`. A 304 answer carries the cached body.
        """
        with self._host_lock(url):
            return self._get(url, headers, max_age)

    def _get(self, url, headers, max_age):
        headers = dict(headers or {})
        max_age = self.max_age if max_age is None else max_age
        cached_body, meta = None, {}
        if self.cache_dir:
            body_path, meta_path = self._cache_paths(url)
            if body_path.exists() and meta_path.exists():
                try:
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    cached_body = body_path.read_text(encoding="utf-8")
                    saved = datetime.fromisoformat(meta["saved_at"])
                except (ValueError, KeyError, OSError):
                    # A broken cache entry is downloaded again.
                    meta, cached_body, saved = {}, None, datetime.min.replace(tzinfo=timezone.utc)
                if cached_body is not None and datetime.now(timezone.utc) - saved < max_age:
                    return Response(url, 200, cached_body, from_cache=True)
                if meta.get("etag"):
                    headers["If-None-Match"] = meta["etag"]
                if meta.get("last_modified"):
                    headers["If-Modified-Since"] = meta["last_modified"]
        response = self._download(url, headers)
        if response.status == 304 and cached_body is not None:
            response.text = cached_body
            response.from_cache = True
        if self.cache_dir and (response.status == 200 or response.status == 304):
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            body_path, meta_path = self._cache_paths(url)
            if response.status == 200:
                write_atomic(body_path, response.text)
            answer_headers = {key.lower(): value for key, value in getattr(response, "headers", {}).items()}
            meta = {
                "url": url,
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "etag": answer_headers.get("etag") or meta.get("etag"),
                "last_modified": answer_headers.get("last-modified") or meta.get("last_modified"),
            }
            write_atomic(meta_path, json.dumps(meta))
        return response

    def summary(self):
        """Count of answers per status code, for the run log.

        Returns
        -------
        A dict ``{status: count}``.
        """
        counts = {}
        for _, status in self.log:
            counts[status] = counts.get(status, 0) + 1
        return counts


def now_iso():
    """Current UTC time as ISO text ending in ``Z``.

    Returns
    -------
    The time string.
    """
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_atomic(path, text):
    """Replace a file in one step, so a stopped run never leaves half a file.

    The text goes to a temporary file in the same folder, which then takes
    the target's name.

    Parameters
    ----------
    path
        Target file.
    text
        Whole new content.

    Returns
    -------
    The path written.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return path


def write_jsonl(records, path):
    """Write raw records one per line, sorted by ``source_id``.

    The file is replaced in one step (:func:`write_atomic`). An empty list
    writes nothing, so a run that read nothing never blanks a file that
    already holds records.

    Parameters
    ----------
    records
        Raw record dicts.
    path
        Target ``data/raw/<source>/<YYYY-MM-DD>.jsonl``.

    Returns
    -------
    The path, written or kept as it was.
    """
    path = Path(path)
    ordered = sorted(records, key=lambda record: str(record.get("source_id")))
    if not ordered:
        return path
    text = "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in ordered)
    return write_atomic(path, text)


def count_lines(path):
    """Number of non-empty lines of a file, 0 when it is missing."""
    path = Path(path)
    if not path.exists():
        return 0
    with open(path, encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def snapshot_check(records, path, min_share=0.5):
    """Whether a full snapshot of a source looks complete enough to keep.

    Sources such as WikiCFP, OpenReview and the deadline lists are read whole
    on every run. A run that lost most of its pages to errors or timeouts
    would otherwise write a short file and push its editions out of the
    data. The new count is compared with the newest earlier file of the
    same source (``<source>/<date>.jsonl``), or with the file being replaced.

    Parameters
    ----------
    records
        Records of this run.
    path
        Target ``data/raw/<source>/<YYYY-MM-DD>.jsonl``.
    min_share
        Smallest accepted share of the earlier count.

    Returns
    -------
    ``None`` when the records may be written, otherwise a short reason.
    """
    path = Path(path)
    count = len(list(records))
    if count == 0:
        return "no records"
    earlier = sorted(item for item in path.parent.glob("*.jsonl") if item.name <= path.name)
    if not earlier:
        return None
    reference = path if path in earlier else earlier[-1]
    previous = count_lines(reference)
    if previous and count < min_share * previous:
        return f"{count} records against {previous} in {reference.name}, below {min_share:.0%}"
    return None


def load_previous_records(path):
    """Load records from the newest earlier snapshot file, keyed by ``source_id``.

    Uses the same reference-file selection as :func:`snapshot_check`. Malformed
    lines and records without a ``source_id`` are skipped.

    Parameters
    ----------
    path
        Target ``data/raw/<source>/<YYYY-MM-DD>.jsonl``.

    Returns
    -------
    Dict mapping ``str(source_id)`` to the raw record dict, or ``{}`` when no
    earlier file exists.
    """
    path = Path(path)
    if not path.parent.exists():
        return {}
    earlier = sorted(item for item in path.parent.glob("*.jsonl") if item.name <= path.name)
    if not earlier:
        return {}
    reference = path if path in earlier else earlier[-1]
    previous = {}
    with open(reference, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict) or not record.get("source_id"):
                continue
            previous[str(record["source_id"])] = record
    return previous


def merge_with_previous(records, path, keep_ids=None):
    """Merge fresh records with untouched records from the previous snapshot.

    Fresh records always replace earlier ones with the same ``source_id``.
    Earlier records absent from ``records`` are carried forward with their
    original ``fetched_at`` when ``keep_ids`` is ``None`` or contains their
    ``source_id``.

    Parameters
    ----------
    records
        Records freshly fetched in this run.
    path
        Target ``data/raw/<source>/<YYYY-MM-DD>.jsonl``.
    keep_ids
        Optional collection of ``source_id`` values eligible to be carried
        forward. When ``None``, every missing earlier record is kept.

    Returns
    -------
    A tuple ``(merged_records, carried_count)``, sorted by ``source_id``.
    """
    previous = load_previous_records(path)
    by_id = {str(record["source_id"]): record for record in records}
    allowed = {str(item) for item in keep_ids} if keep_ids is not None else None
    carried = 0
    for source_id, prev_record in previous.items():
        if source_id in by_id:
            continue
        if allowed is not None and source_id not in allowed:
            continue
        by_id[source_id] = prev_record
        carried += 1
    merged = sorted(by_id.values(), key=lambda record: str(record.get("source_id")))
    return merged, carried


# Raw fields left out of a record that has no value for them.
OPTIONAL_FIELDS = ("venues",)


def raw_record(source, source_id, fetched_at, **fields):
    """A ``cfp.raw/1`` record with every field of the data model present.

    Parameters
    ----------
    source
        Source name, also the folder under ``data/raw``.
    source_id
        Id of the listing inside the source.
    fetched_at
        ISO time of the download.
    **fields
        Any other field of ``docs/DATA_MODEL.md``. Unknown names go in
        ``extra``.

    Returns
    -------
    The record dict.
    """
    record = {
        "schema": "cfp.raw/1", "source": source, "source_id": str(source_id), "fetched_at": fetched_at,
        "source_url": None, "title": None, "acronym": None, "year": None, "name": None, "kind": None,
        "parent": None, "location": None, "city": None, "country": None, "start": None, "end": None,
        "when": None, "homepage": None, "milestones": [], "topics": [], "publisher": None,
        "sponsors": [], "proceedings": [], "extra": {}, "original": None,
    }
    for key, value in fields.items():
        if key in record:
            record[key] = value
        elif key in OPTIONAL_FIELDS:
            # Written only when the source gives it, so records of sources
            # that never do stay as they were.
            if value not in (None, [], ""):
                record[key] = value
        else:
            record["extra"][key] = value
    return record


def milestone(milestone_type, label, at, track="main", timezone_name=None, status=None, previous=None):
    """One raw milestone in the data model's shape.

    Parameters
    ----------
    milestone_type
        ``submission``, ``abstract``, ``notification``, ``camera_ready`` or
        ``None`` when the source does not say.
    label
        Source wording.
    at
        Date text as given.
    track
        Track name, ``main`` by default.
    timezone_name
        Zone as the source gives it (``AoE``, ``UTC-12``), or ``None``.
    status
        ``confirmed``, ``tentative`` and so on, or ``None`` to let the
        normalizer decide from the source.
    previous
        Earlier dates the source itself shows.

    Returns
    -------
    The milestone dict.
    """
    return {"type": milestone_type, "label": label, "track": track, "at": at, "timezone": timezone_name,
            "status": status, "previous": list(previous or [])}
