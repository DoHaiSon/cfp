"""Tests for the polite HTTP client used by the source fetchers."""

import http.client
import io
import urllib.error
from email.message import Message

import pytest

from pipeline.adapters.http import PoliteClient, USER_AGENT, clean_url, milestone, raw_record


class FakeAnswer:
    """Minimal stand-in for an ``urlopen`` answer."""

    def __init__(self, body, status=200, headers=None):
        self.status = status
        self.headers = Message()
        for key, value in (headers or {}).items():
            self.headers[key] = value
        self.headers["Content-Type"] = "text/plain; charset=utf-8"
        self._body = body.encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def make_opener(pages, seen):
    """Opener that answers from a dict ``{url: (status, body, headers)}``."""

    def opener(request, timeout):
        seen.append((request.full_url, dict(request.header_items())))
        status, body, headers = pages.get(request.full_url, (404, "", {}))
        if status >= 400 or status == 304:
            message = Message()
            raise urllib.error.HTTPError(request.full_url, status, "x", message, io.BytesIO(b""))
        return FakeAnswer(body, status, headers)

    return opener


def test_robots_disallow_and_crawl_delay(tmp_path):
    pages = {
        "https://a.test/robots.txt": (200, "User-agent: *\nDisallow: /private\nCrawl-delay: 5\n", {}),
        "https://a.test/one": (200, "one", {}),
        "https://a.test/two": (200, "two", {}),
    }
    seen, waits = [], []
    client = PoliteClient(cache_dir=None, min_delay=1, sleep=waits.append, opener=make_opener(pages, seen))
    assert client.get("https://a.test/private/x").status == -1
    assert client.get("https://a.test/one").text == "one"
    assert client.get("https://a.test/two").text == "two"
    assert waits and max(waits) > 4
    assert all(headers.get("User-agent") == USER_AGENT for _, headers in seen)


def test_cache_and_conditional_request(tmp_path):
    pages = {
        "https://b.test/robots.txt": (404, "", {}),
        "https://b.test/feed": (200, "body", {"ETag": '"v1"'}),
    }
    seen = []
    client = PoliteClient(cache_dir=tmp_path, min_delay=0, sleep=lambda s: None, opener=make_opener(pages, seen))
    assert client.get("https://b.test/feed").text == "body"
    assert client.get("https://b.test/feed").from_cache
    pages["https://b.test/feed"] = (304, "", {})
    again = client.get("https://b.test/feed", max_age=__import__("datetime").timedelta(0))
    assert again.ok and again.text == "body"
    assert seen[-1][1].get("If-none-match") == '"v1"'


def test_no_retry_on_403(tmp_path):
    pages = {"https://c.test/robots.txt": (404, "", {}), "https://c.test/x": (403, "", {})}
    seen = []
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda s: None, opener=make_opener(pages, seen))
    assert client.get("https://c.test/x").status == 403
    assert sum(1 for url, _ in seen if url.endswith("/x")) == 1


def test_raw_record_shape():
    record = raw_record("wikicfp", 12, "2026-12-15T00:00:00Z", title="X 2027", wiki_id=5,
                        milestones=[milestone("submission", "Submission Deadline", "Mar 1, 2027")])
    assert record["source_id"] == "12" and record["extra"] == {"wiki_id": 5}
    assert record["milestones"][0]["track"] == "main"

@pytest.mark.parametrize("raw, cleaned", [
    ("https://example.org/Call For Papers.html", "https://example.org/Call%20For%20Papers.html"),
    ("https://example.org/a%20b.html", "https://example.org/a%20b.html"),
    ("https://example.org/cfp?track=main&y=2027", "https://example.org/cfp?track=main&y=2027"),
    ("https://example.org/Ngày quan trọng", "https://example.org/Ng%C3%A0y%20quan%20tr%E1%BB%8Dng"),
    (" https://example.org/dates\n", "https://example.org/dates"),
    ("https://example.org/page#dates", "https://example.org/page"),
])
def test_clean_url_encodes_what_a_request_line_cannot_carry(raw, cleaned):
    assert clean_url(raw) == cleaned


class Answer(io.BytesIO):
    status = 200

    def __init__(self, body):
        super().__init__(body)
        self.headers = http.client.HTTPMessage()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_link_with_spaces_is_downloaded_encoded():
    asked = []

    def opener(request, timeout):
        asked.append(request.full_url)
        return Answer(b"ok")

    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda s: None, opener=opener)
    client.robots["https://example.org"] = type("Allow", (), {
        "can_fetch": lambda self, agent, url: True, "crawl_delay": lambda self, agent: None})()
    answer = client.get("https://example.org/Call For Papers.html")
    assert answer.status == 200
    assert asked == ["https://example.org/Call%20For%20Papers.html"]


def test_malformed_address_fails_without_stopping_the_run():
    def opener(request, timeout):
        raise http.client.InvalidURL("URL can't contain control characters.")

    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda s: None, opener=opener)
    client.robots["https://example.org"] = type("Allow", (), {
        "can_fetch": lambda self, agent, url: True, "crawl_delay": lambda self, agent: None})()
    answer = client.get("https://example.org/dates")
    assert answer.status == -1
    assert "bad address" in answer.error


def test_one_request_at_a_time_per_host_and_hosts_in_parallel():
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor

    active = {}
    peak = {}
    overlap = []
    guard = threading.Lock()

    def opener(request, timeout):
        host = request.full_url.split("/")[2]
        with guard:
            active[host] = active.get(host, 0) + 1
            peak[host] = max(peak.get(host, 0), active[host])
            overlap.append(sum(active.values()))
        time.sleep(0.05)
        with guard:
            active[host] -= 1
        return FakeAnswer("ok")

    client = PoliteClient(cache_dir=None, min_delay=0, opener=opener, sleep=lambda seconds: None)
    urls = [f"https://h{index % 4}.example/{index}" for index in range(16)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(client.get, urls))
    assert all(answer.ok for answer in answers)
    assert max(peak.values()) == 1
    assert max(overlap) > 1
    # robots.txt is read once per host, even with many threads.
    robots = [url for url, _ in client.log if url.endswith("/robots.txt")]
    assert sorted(robots) == sorted({f"https://h{index}.example/robots.txt" for index in range(4)})


def test_empty_write_keeps_the_existing_file(tmp_path):
    from pipeline.adapters.http import write_jsonl

    path = tmp_path / "src" / "2026-12-17.jsonl"
    write_jsonl([raw_record("src", "a", "2026-12-17T00:00:00Z")], path)
    write_jsonl([], path)
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1
    write_jsonl([], tmp_path / "src" / "2026-12-18.jsonl")
    assert not (tmp_path / "src" / "2026-12-18.jsonl").exists()
    assert not [item for item in path.parent.iterdir() if item.name.endswith(".tmp")]


def test_snapshot_check_refuses_a_short_run(tmp_path):
    from pipeline.adapters.http import snapshot_check, write_jsonl

    folder = tmp_path / "src"
    write_jsonl([raw_record("src", str(index), "2026-12-10T00:00:00Z") for index in range(10)],
                folder / "2026-12-10.jsonl")
    few = [raw_record("src", str(index), "2026-12-17T00:00:00Z") for index in range(3)]
    enough = few + [raw_record("src", str(index), "2026-12-17T00:00:00Z") for index in range(3, 6)]
    assert "below" in snapshot_check(few, folder / "2026-12-17.jsonl")
    assert snapshot_check(enough, folder / "2026-12-17.jsonl") is None
    assert snapshot_check([], folder / "2026-12-17.jsonl") == "no records"
    assert snapshot_check(few, tmp_path / "new" / "2026-12-17.jsonl") is None


def test_load_previous_and_merge_with_previous(tmp_path):
    from pipeline.adapters.http import load_previous_records, merge_with_previous, write_jsonl

    folder = tmp_path / "src"
    target = folder / "2026-12-28.jsonl"
    assert load_previous_records(target) == {}

    prev_path = folder / "2026-12-21.jsonl"
    old_a = raw_record("src", "a", "2026-12-21T00:00:00Z", name="Old A")
    old_b = raw_record("src", "b", "2026-12-21T00:00:00Z", name="Old B")
    old_c = raw_record("src", "c", "2026-12-21T00:00:00Z", name="Old C")
    write_jsonl([old_a, old_b, old_c], prev_path)

    loaded = load_previous_records(target)
    assert set(loaded) == {"a", "b", "c"}

    fresh_a = raw_record("src", "a", "2026-12-28T00:00:00Z", name="Fresh A")
    merged, carried = merge_with_previous([fresh_a], target, keep_ids={"a", "b"})
    assert carried == 1
    by_id = {record["source_id"]: record for record in merged}
    assert set(by_id) == {"a", "b"}
    assert by_id["a"]["name"] == "Fresh A"
    assert by_id["a"]["fetched_at"] == "2026-12-28T00:00:00Z"
    assert by_id["b"]["name"] == "Old B"
    assert by_id["b"]["fetched_at"] == "2026-12-21T00:00:00Z"

