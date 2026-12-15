"""Tests of the WikiCFP fetcher on pages downloaded from www.wikicfp.com.

The fixtures in ``fixtures/wikicfp`` are trimmed copies of real WikiCFP
pages (content under CC BY-SA 3.0).
"""

import io
import json
import urllib.error
from datetime import date
from email.message import Message
from pathlib import Path

import jsonschema
import pytest

from pipeline.adapters import wikicfp
from pipeline.adapters.http import PoliteClient

from .conftest import REPO, candidate

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "wikicfp"
# Day the fixture pages were downloaded.
TODAY = date(2026, 12, 15)
SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))


def read(name):
    """Text of a fixture file."""
    return (FIXTURES / name).read_text(encoding="utf-8")


class FakeAnswer:
    """Minimal stand-in for an ``urlopen`` answer."""

    def __init__(self, body):
        self.status = 200
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"
        self._body = body.encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


SITE = {
    "http://www.wikicfp.com/robots.txt": "robots.txt",
    "http://www.wikicfp.com/cfp/rss?cat=computer%20science": "rss-cs.xml",
    "http://www.wikicfp.com/cfp/rss": "rss-all.xml",
    "http://www.wikicfp.com/cfp/call?conference=computer%20science&page=1": "call-cs-p1.html",
    "http://www.wikicfp.com/cfp/call?conference=computer%20science&page=2": "call-cs-p2.html",
    "http://www.wikicfp.com/cfp/servlet/tool.search?q=vietnam&year=f": "search-vietnam.html",
    "http://www.wikicfp.com/cfp/servlet/event.showcfp?eventid=204870": "event-204870.html",
    "http://www.wikicfp.com/cfp/servlet/event.showcfp?eventid=204663": "event-204663.html",
}


def make_client(tmp_path, seen):
    """Polite client that answers from the fixtures and 404 otherwise."""

    def opener(request, timeout):
        seen.append(request.full_url)
        name = SITE.get(request.full_url)
        if name is None:
            raise urllib.error.HTTPError(request.full_url, 404, "x", Message(), io.BytesIO(b""))
        return FakeAnswer(read(name))

    return PoliteClient(cache_dir=tmp_path / "cache", sleep=lambda seconds: None, opener=opener)


CONFIG = {
    "listing_pages": 3, "fresh_pages": 2, "max_listing_requests": 50, "max_event_requests": 250,
    "max_minutes": 5, "search_year": "f", "all_feed": True,
    "all_feed_places": ["vietnam", "hanoi", "ho chi minh"],
    "categories": [{"name": "computer science"}],
    "searches": ["vietnam"],
}


def without_source(record):
    """Record fields for :func:`candidate`, which sets ``source`` itself."""
    return {key: value for key, value in record.items() if key != "source"}


def test_titles_give_acronym_and_year():
    cases = {
        "CPSIoT 2027  2027 : 15th International Conference on Cyber-Physical Systems":
            ("CPSIoT", 2027, "15th International Conference on Cyber-Physical Systems"),
        "IFAC INCOM SIMCA   2027": ("IFAC INCOM SIMCA", 2027, None),
        "IEEE SmartNets 2027 : 2027 IEEE International Conference": ("IEEE SmartNets", 2027, "2027 IEEE International Conference"),
        "APT Warfare [Call for book Chapter]  2027 : Advanced Persistent Threats Warfare":
            ("APT Warfare", 2027, "Advanced Persistent Threats Warfare"),
        "JCIS 2027 : JCIS 2027 : XXII Jornadas": ("JCIS", 2027, "JCIS 2027 : XXII Jornadas"),
        "SI: AI for Control Systems 2027 : Special Issue": ("SI: AI for Control Systems", 2027, "Special Issue"),
        "ICOMBS 2027 : 13th IBS Conference on Marketing &amp;amp; Business Strategy":
            ("ICOMBS", 2027, "13th IBS Conference on Marketing & Business Strategy"),
        "NOYEAR : Something": ("NOYEAR", None, "Something"),
    }
    for title, expected in cases.items():
        assert wikicfp.parse_title(title) == expected, title


def test_event_page_fields():
    parsed = wikicfp.parse_event(read("event-204870.html"))
    assert parsed["title"] == "CPSIoT 2027 2027 : 15th International Conference on Cyber-Physical Systems"
    assert parsed["name"] == "15th International Conference on Cyber-Physical Systems"
    assert (parsed["start"], parsed["end"]) == ("2027-06-08", "2027-06-11")
    assert parsed["homepage"] == "https://mecoconference.me/cpsiot2027/"
    assert parsed["topics"] == ["computer science", "internet of things", "machine learning", "artificial intelligence"]
    assert parsed["fields"]["When"] == "Jun 8, 2027 - Jun 11, 2027"
    assert parsed["fields"]["Where"] == "Budva, Montenegro"
    assert [(m["type"], m["label"], m["at"]) for m in parsed["milestones"]] == [
        ("submission", "Submission Deadline", "Mar 31, 2027"),
        ("notification", "Notification Due", "Apr 15, 2027"),
        ("camera_ready", "Final Version Due", "Apr 30, 2026"),
    ]
    other = wikicfp.parse_event(read("event-204663.html"))
    assert other["homepage"] == "https://www.aischolar.com/u/Q7NbAr"
    assert [(m["type"], m["at"]) for m in other["milestones"]] == [
        ("submission", "Dec 15, 2026"), ("camera_ready", "Jan 1, 2027")]


def test_extended_deadline_keeps_the_old_date():
    # Shape of a WikiCFP date cell with an extension; no sample page had one.
    cell = ('<span property="v:startDate" content="2027-04-15T00:00:00">Apr 15, 2027</span></span>'
            ' (<span style="text-decoration: line-through">Mar 31, 2027</span>)')
    assert wikicfp.split_dates(cell) == ("Apr 15, 2027", "2027-04-15T00:00:00", ["Mar 31, 2027"])
    assert wikicfp.split_dates("Apr 15, 2027 (Mar 31, 2027)") == ("Apr 15, 2027", None, ["Mar 31, 2027"])
    assert wikicfp.split_dates("TBD") == (None, None, [])


def test_listing_pages():
    rows, last_page = wikicfp.parse_listing(read("call-cs-p1.html"))
    assert len(rows) == 20 and last_page == 459
    first = rows[0]
    assert (first["eventid"], first["copyownerid"], first["short"]) == ("203196", "12192", "IFAC INCOM SIMCA 2027")
    assert (first["when"], first["where"], first["deadline"]) == ("Jun 28, 2027 - Jun 30, 2027", "Nantes, France", "Dec 14, 2026")
    # A row whose link is followed by the "(new)" picture.
    bdicn = next(row for row in rows if row["eventid"] == "204663")
    assert bdicn["where"] == "Guiyang, China"
    journal = next(row for row in rows if row["eventid"] == "191647")
    assert journal["when"] is None and journal["where"] is None
    rows2, _ = wikicfp.parse_listing(read("call-cs-p2.html"))
    assert len(rows2) == 20
    assert not {row["eventid"] for row in rows} & {row["eventid"] for row in rows2}


def test_search_without_results():
    assert wikicfp.parse_listing(read("search-vietnam.html")) == ([], None)


def test_rss_items():
    items = wikicfp.parse_rss(read("rss-cs.xml"))
    assert len(items) == 20
    first = items[0]
    assert (first["eventid"], first["copyownerid"]) == ("204870", "184327")
    assert (first["name"], first["where"], first["when"]) == (
        "15th International Conference on Cyber-Physical Systems", "Budva, Montenegro", "Jun 8, 2027 - Jun 11, 2027")
    everything = wikicfp.parse_rss(read("rss-all.xml"))
    in_vietnam = [item["eventid"] for item in everything if wikicfp.place_matches(item, ["vietnam", "hanoi"])]
    assert len(everything) == 50 and len(in_vietnam) == 2
    assert all(item["where"] is None for item in everything if "Philosophical Counselor" in item["title"])


def test_priority_puts_new_events_and_near_deadlines_first():
    today = TODAY
    keys = {
        "new_far": wikicfp.event_priority({"deadline": "Mar 1, 2027"}, "missing", today),
        "new_near": wikicfp.event_priority({"deadline": "Dec 20, 2026"}, "missing", today),
        "old_near": wikicfp.event_priority({"deadline": "Dec 16, 2026"}, "stale", today),
        "old_past": wikicfp.event_priority({"deadline": "Dec 1, 2026"}, "stale", today),
        "old_unknown": wikicfp.event_priority({}, "stale", today),
    }
    assert sorted(keys, key=keys.get) == ["new_near", "new_far", "old_near", "old_unknown", "old_past"]


def test_fetch_run_writes_valid_records(tmp_path):
    seen = []
    client = make_client(tmp_path, seen)
    records, log = wikicfp.fetch(CONFIG, client, out_dir=tmp_path / "out", today=TODAY)
    by_id = {record["source_id"]: record for record in records}
    assert len(by_id) == len(records)
    # 20 RSS items, 40 listing rows (some shared), 2 Vietnam items of the site feed.
    assert {"204870", "204663", "203196", "191479"} <= set(by_id)
    assert log["listing_pages"] == 2 and log["rss"] == 2 and log["searches"] == 1
    # Page 3 answers 404 (not in the fixtures), which ends the category.
    assert [url for url in seen if "call?" in url][-1].endswith("page=3")
    for record in records:
        jsonschema.validate(record, SCHEMA)
        assert record["source_url"] == wikicfp.event_url(record["source_id"])
        assert "copyownerid" not in record["source_url"]
    full = by_id["204870"]
    assert full["extra"]["partial"] is False
    assert full["extra"]["copyownerid"] == "184327"
    assert full["extra"]["listed_in"] == ["rss:computer science"]
    assert full["original"]["Submission Deadline"] == "Mar 31, 2027"
    partial = by_id["203196"]
    assert partial["extra"]["partial"] is True
    assert partial["extra"]["listed_in"] == ["category:computer science"]
    assert [(m["type"], m["label"], m["at"]) for m in partial["milestones"]] == [(None, "Deadline", "Dec 14, 2026")]
    vietnam = [record for record in records if "rss:all" in record["extra"]["listed_in"]]
    assert sorted(record["acronym"] for record in vietnam) == ["EXTRAAMAS", "LM4GR"]
    assert all(record["location"] == "Hanoi, Vietnam" for record in vietnam)
    written = sorted((tmp_path / "out").glob("*.jsonl"))
    assert len(written) == 1 and sum(1 for _ in open(written[0], encoding="utf-8")) == len(records)


def test_event_budget_and_cache(tmp_path):
    seen = []
    client = make_client(tmp_path, seen)
    config = dict(CONFIG, max_event_requests=1, all_feed=False, searches=[])
    records, log = wikicfp.fetch(config, client, out_dir=None, today=TODAY)
    event_requests = [url for url in seen if "event.showcfp" in url]
    assert len(event_requests) == 1 and log["event_requests"] == 1
    # Nothing was fetched before, so the nearest upcoming listed deadline wins.
    assert event_requests[0] in {wikicfp.event_url(eventid) for eventid in ("201650", "199962", "191400", "200044",
                                                                            "191743", "194959", "191401", "202738",
                                                                            "192578", "194359", "204663")}
    assert log["partial"] == len(records) - log["event_pages"]
    # A second run reads listing and event pages from the cache.
    seen.clear()
    wikicfp.fetch(config, client, out_dir=None, today=TODAY)
    assert not [url for url in seen if url.endswith(("page=1", "page=2")) or "rss" in url]
    assert not [url for url in seen if "eventid=204870" in url or "eventid=204663" in url][1:]


def test_candidates_from_records(tmp_path):
    records, _ = wikicfp.fetch(CONFIG, make_client(tmp_path, []), out_dir=None, today=TODAY)
    by_id = {record["source_id"]: record for record in records}
    cpsiot = candidate(source="wikicfp", official=False, **without_source(by_id["204870"]))
    assert (cpsiot["acronym"], cpsiot["year"]) == ("CPSIoT", 2027)
    assert cpsiot["name"] == "15th International Conference on Cyber-Physical Systems"
    assert (cpsiot["start"], cpsiot["end"]) == ("2027-06-08", "2027-06-11")
    assert cpsiot["homepage"] == "https://mecoconference.me/cpsiot2027/"
    assert [(m["type"], m["at"][:10], m["status"]) for m in cpsiot["milestones"]] == [
        ("submission", "2027-03-31", "tentative"),
        ("notification", "2027-04-15", "tentative"),
        ("camera_ready", "2027-04-30", "tentative"),
    ]
    # The page types the camera-ready date with 2026, before the notification.
    assert by_id["204870"]["extra"]["dates_moved"] == [{"type": "camera_ready", "from": "Apr 30, 2026", "to": "Apr 30, 2027"}]
    bdicn = candidate(source="wikicfp", official=False, **without_source(by_id["204663"]))
    assert (bdicn["acronym"], bdicn["year"], bdicn["location"]) == ("BDICN", 2027, "Guiyang, China")
    assert [(m["type"], m["at"][:10]) for m in bdicn["milestones"]] == [
        ("submission", "2026-12-15"), ("camera_ready", "2027-01-01")]
    partial = candidate(source="wikicfp", official=False, **without_source(by_id["203196"]))
    assert (partial["acronym"], partial["year"]) == ("IFAC INCOM SIMCA", 2027)
    assert (partial["start"], partial["end"]) == ("2027-06-28", "2027-06-30")
    assert [(m["type"], m["at"][:10]) for m in partial["milestones"]] == [("submission", "2026-12-14")]


def test_cli_reports_refusal(tmp_path, monkeypatch, capsys):
    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 403, "x", Message(), io.BytesIO(b""))

    monkeypatch.setattr(wikicfp, "OUT_DIR", tmp_path / "out")
    monkeypatch.setattr(wikicfp, "PoliteClient",
                        lambda **kwargs: PoliteClient(cache_dir=None, sleep=lambda s: None, opener=refuse))
    config_path = tmp_path / "config.yaml"
    config_path.write_text(json.dumps(CONFIG), encoding="utf-8")
    assert wikicfp.main(["fetch", "--config", str(config_path)]) == 1
    assert "403" in capsys.readouterr().out


def test_dates_of_another_year_are_dropped():
    assert wikicfp.dates_fit_year(2027, start="2027-05-02")
    assert wikicfp.dates_fit_year(2027, start="2026-12-14")
    assert not wikicfp.dates_fit_year(2027, start="2022-02-27")
    assert not wikicfp.dates_fit_year(2027, when="Feb 27, 2022 - Feb 28, 2022")
    assert wikicfp.dates_fit_year(2027, when="N/A")
    assert not wikicfp.dates_fit_year(2027, when="Feb 2026")
    assert not wikicfp.dates_fit_year(2027, when="Feb 27, 2026 - Mar 1, 2026")
    assert wikicfp.dates_fit_year(2027, when="Dec 30, 2026 - Jan 2, 2027")
    assert not wikicfp.dates_fit_year(2027, when="2026")
    assert wikicfp.dates_fit_year(None, start="2022-02-27")
    record = wikicfp.record_from_listing("1", {"title": "FCST 2027", "when": "Feb 27, 2022 - Feb 28, 2022"},
                                         "2026-12-15T00:00:00Z")
    assert record["when"] is None
    assert record["extra"]["dates_other_year"] == "Feb 27, 2022 - Feb 28, 2022"


def test_missing_series_reads_coverage_report(tmp_path):
    report = tmp_path / "series_coverage.json"
    report.write_text(json.dumps({"series": [
        {"acronym": "NDSS", "name": "Network and Distributed System Security Symposium", "status": "covered"},
        {"acronym": "COLING", "name": "International Conference on Computational Linguistics", "status": "stale"},
        {"acronym": "ACC", "name": "American Control Conference", "status": "missing"},
    ]}), encoding="utf-8")
    assert [item["acronym"] for item in wikicfp.missing_series(report)] == ["ACC", "COLING"]
    assert wikicfp.missing_series(tmp_path / "absent.json") == []


def test_series_rows_need_matching_acronym_and_name():
    series = {"acronym": "ACC", "name": "American Control Conference"}
    assert wikicfp.matches_series({"short": "ACC 2027", "name": "2027 American Control Conference"}, series)
    assert not wikicfp.matches_series({"short": "ACC 2027", "name": "Asian Conference on Computing"}, series)
    assert not wikicfp.matches_series({"short": "ACCV 2026", "name": "Asian Conference on Computer Vision"}, series)


def test_missing_series_are_searched(tmp_path):
    report = tmp_path / "series_coverage.json"
    report.write_text(json.dumps({"series": [
        {"acronym": "ACC", "name": "American Control Conference", "status": "missing"}]}), encoding="utf-8")
    page = ('<tr bgcolor="#f6f6f6"><td rowspan="2" align="left"><a href="/cfp/servlet/event.showcfp?eventid=1&amp;'
            'copyownerid=2">ACC 2027</a></td><td align="left" colspan="3">2027 American Control Conference</td></tr>'
            '<tr bgcolor="#f6f6f6"><td align="left">May 26, 2027 - May 28, 2027</td><td align="left">New Orleans, USA'
            '</td><td align="left">Sep 20, 2026</td></tr>'
            '<tr bgcolor="#e6e6e6"><td rowspan="2" align="left"><a href="/cfp/servlet/event.showcfp?eventid=3&amp;'
            'copyownerid=4">ACC 2027</a></td><td align="left" colspan="3">Asian Conference on Computing</td></tr>'
            '<tr bgcolor="#e6e6e6"><td align="left">N/A</td><td align="left">N/A</td><td align="left">Jan 1, 2027'
            '</td></tr>')
    seen = []

    def opener(request, timeout):
        seen.append(request.full_url)
        if request.full_url == wikicfp.search_url("ACC", "f"):
            return FakeAnswer(page)
        raise urllib.error.HTTPError(request.full_url, 404, "x", Message(), io.BytesIO(b""))

    client = PoliteClient(cache_dir=tmp_path / "cache", sleep=lambda seconds: None, opener=opener)
    config = dict(CONFIG, all_feed=False, searches=[], categories=[], max_event_requests=0,
                  missing_series={"file": str(report)})
    records, log = wikicfp.fetch(config, client, out_dir=None, today=TODAY)
    assert log["series_hits"] == {"ACC": 1}
    assert [record["source_id"] for record in records] == ["1"]
    assert records[0]["extra"]["listed_in"] == ["series:ACC"]


@pytest.mark.parametrize("title, expected", [
    ("EuroS&P 2027 Workshops 2027 : IEEE EuroS&P 2027 - Call for Workshop Proposals", True),
    ("CFW ICIN 2026 : Call For Workshop Proposals - 29th Conference on Innovation in Clouds", True),
    ("Call for Tutorial and Workshop Proposals", True),
    ("Call for Papers and Proposals", False),
    ("ICASSP 2027 : Call for Papers, Tutorial and Workshop Proposals", False),
    ("ICPR 2026 : International Conference on Pattern Recognition", False),
])
def test_proposal_calls(title, expected):
    """A call for workshop or tutorial proposals is not a call for papers."""
    assert wikicfp.is_proposal_call(title) is expected


def posting(eventid, milestones, start="2024-12-05", end="2024-12-07"):
    return wikicfp.raw_record(
        "wikicfp", eventid, "2026-12-15T00:00:00Z", acronym="TOCS", year=2024, start=start, end=end,
        when="Dec 5, 2024 - Dec 7, 2024",
        milestones=[wikicfp.milestone(kind, label, at) for kind, label, at in milestones])


def test_older_posting_follows_the_newest():
    """TOCS 2024: the newer posting moved the notification past the old camera-ready date."""
    older = posting("181865", [("submission", "Submission Deadline", "Aug 15, 2024"),
                               ("notification", "Notification Due", "Sep 15, 2024"),
                               ("camera_ready", "Final Version Due", "Oct 15, 2024")])
    newer = posting("182084", [("submission", "Submission Deadline", "Sep 30, 2024"),
                               ("notification", "Notification Due", "Oct 20, 2024")])
    other_year = posting("175600", [("camera_ready", "Final Version Due", "Oct 15, 2023")],
                         start="2023-12-15", end="2023-12-16")
    assert wikicfp.reconcile_postings([newer, older, other_year]) == 1
    assert [m["type"] for m in older["milestones"]] == ["submission", "notification"]
    assert older["extra"]["dates_out_of_order"] == [
        {"type": "camera_ready", "at": "Oct 15, 2024", "label": "Final Version Due", "newer_posting": "182084"}]
    assert len(newer["milestones"]) == 2 and len(other_year["milestones"]) == 1


def test_older_posting_keeps_dates_that_fit():
    """A camera-ready the newer posting leaves out stays when it still fits."""
    older = posting("181865", [("submission", "Submission Deadline", "Aug 15, 2024"),
                               ("camera_ready", "Final Version Due", "Nov 15, 2024")])
    newer = posting("182084", [("submission", "Submission Deadline", "Sep 30, 2024"),
                               ("notification", "Notification Due", "Oct 20, 2024")])
    assert wikicfp.reconcile_postings([older, newer]) == 0
    assert len(older["milestones"]) == 2


def test_december_posting_takes_the_year_of_its_dates():
    """TOCS 2024 held Dec 15, 2023 is the 2023 edition when another TOCS 2024 is held in 2024."""
    december = posting("175600", [("camera_ready", "Final Version Due", "Oct 15, 2023")],
                       start="2023-12-15", end="2023-12-16")
    in_year = posting("182084", [("notification", "Notification Due", "Oct 20, 2024")])
    alone = wikicfp.raw_record("wikicfp", "1", "2026-12-15T00:00:00Z", acronym="WSC", year=2027,
                               start="2026-12-28", end="2026-12-30")
    assert wikicfp.settle_december_years([december, in_year, alone]) == 1
    assert december["year"] == 2023 and december["extra"]["title_year"] == 2024
    assert in_year["year"] == 2024
    # Held in December with no posting in the title's year: the title's year stays.
    assert alone["year"] == 2027 and "title_year" not in alone["extra"]
