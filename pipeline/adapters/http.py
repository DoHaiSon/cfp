"""Polite HTTP downloads shared by the source fetchers.

Every fetcher downloads through :class:`PoliteClient`, which

- sends one honest User-Agent that names the project, never a browser's,
- reads each host's ``robots.txt`` once and refuses paths it disallows,
- waits between two requests to the same host, at least the host's
  ``Crawl-delay`` when it gives one,
- keeps a cache on disk with ``ETag`` and ``Last-Modified`` so an unchanged
  page costs one small conditional request, and a page fetched less than
  ``max_age`` ago costs none,
- retries only on network errors and 5xx answers, with a growing pause.

A refused or failed request is returned as a :class:`Response` with its real
status code. Fetchers report it and go on. They never retry a 403 or a 429
with other headers or another route.
"""

import hashlib
import http.client
import json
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

    def _host(self, url):
        parts = urllib.parse.urlsplit(url)
        return f"{parts.scheme}://{parts.netloc}"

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
        headers = dict(headers or {})
        max_age = self.max_age if max_age is None else max_age
        cached_body, meta = None, {}
        if self.cache_dir:
            body_path, meta_path = self._cache_paths(url)
            if body_path.exists() and meta_path.exists():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                cached_body = body_path.read_text(encoding="utf-8")
                saved = datetime.fromisoformat(meta["saved_at"])
                if datetime.now(timezone.utc) - saved < max_age:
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
                body_path.write_text(response.text, encoding="utf-8")
            answer_headers = {key.lower(): value for key, value in getattr(response, "headers", {}).items()}
            meta = {
                "url": url,
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "etag": answer_headers.get("etag") or meta.get("etag"),
                "last_modified": answer_headers.get("last-modified") or meta.get("last_modified"),
            }
            meta_path.write_text(json.dumps(meta), encoding="utf-8")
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


def write_jsonl(records, path):
    """Write raw records one per line, sorted by ``source_id``.

    Parameters
    ----------
    records
        Raw record dicts.
    path
        Target ``data/raw/<source>/<YYYY-MM-DD>.jsonl``.

    Returns
    -------
    The path written.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(records, key=lambda record: str(record.get("source_id")))
    with open(path, "w", encoding="utf-8") as handle:
        for record in ordered:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return path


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
