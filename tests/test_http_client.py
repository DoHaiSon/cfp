"""Tests for the shared polite HTTP client."""

import http.client
import io

import pytest

from pipeline.adapters.http import PoliteClient, clean_url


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
