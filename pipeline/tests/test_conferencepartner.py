"""Tests of the Conference Partner adapter on rows copied from its real snapshot."""

import io
import json
import urllib.error
import urllib.parse
from datetime import date
from email.message import Message
from pathlib import Path

import jsonschema

from pipeline.adapters import conferencepartner as cp
from pipeline.adapters.http import PoliteClient
from pipeline.tests.conftest import FIXTURES, REPO, candidate

FETCHED = "2026-12-17T07:00:00Z"
SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))
SETTINGS = cp.load_config()
# The fixture holds a handful of rows; the real snapshot has about 1,000.
SMALL = dict(SETTINGS, min_snapshot_rows=1)
SNAPSHOT_TEXT = (FIXTURES / "conferencepartner" / "upcoming-deadlines.json").read_text(encoding="utf-8")
SNAPSHOT = json.loads(SNAPSHOT_TEXT)
TODAY = date(2026, 12, 17)


def records():
    found, skipped = cp.rows_to_records(SNAPSHOT["conferences"], FETCHED, SETTINGS)
    assert skipped == 0
    return {record["acronym"]: record for record in found}


def test_every_record_matches_the_raw_schema():
    for record in records().values():
        jsonschema.validate(record, SCHEMA)
        json.dumps(record)


def test_fields_of_one_conference():
    record = records()["ICISN"]
    assert record["source"] == "conferencepartner"
    assert record["source_id"] == "4152-2027"
    assert record["year"] == 2027 and record["start"] == "2027-03-20"
    assert record["location"] == "Hai Phong, Vietnam"
    assert record["source_url"] == "https://www.myhuiban.com/conference/4152"
    assert record["homepage"] is None
    assert record["kind"] is None
    assert [m["type"] for m in record["milestones"]][0] == "submission"
    assert record["milestones"][0]["at"] == "2026-12-25"
    assert record["extra"]["attribution"] == "Conference Partner (myhuiban.com)"
    assert "cp_index" not in record["original"]


def test_acronym_loses_stray_quote_and_extended_deadline_is_labelled():
    found = records()
    assert "ICAIE" in found
    extended = [r for r in found.values() if r["original"].get("is_extended")]
    assert extended
    for record in extended:
        assert record["milestones"][0]["label"] == "Submission Deadline (extended)"


def test_ranks_kept_as_listed_and_fields_mapped_to_known_labels():
    found = records()
    ranked = [r for r in found.values() if r["original"].get("core_rank")]
    assert ranked and all(r["extra"]["listed_ranks"]["core_rank"] for r in ranked)
    known = set(json.dumps(SETTINGS["fields"]).strip("{}").split('"'))
    for record in found.values():
        assert all(topic in known for topic in record["topics"])
    networked = [r for r in found.values() if "network" in (r["original"].get("fields") or [])]
    assert networked and all("Network System" in r["topics"] for r in networked)


def test_rows_without_id_or_date_are_skipped_and_odd_detail_pages_are_not_trusted():
    rows = [
        {"id": None, "short_name": "X", "conference_date": "2027-01-01"},
        {"id": 7, "short_name": "Y", "conference_date": "soon"},
        {"id": 8, "short_name": "Z", "submission_date": "2027-02-01", "detail_page": "https://evil.example/8"},
    ]
    found, skipped = cp.rows_to_records(rows, FETCHED, SETTINGS)
    assert skipped == 2
    assert found[0]["source_url"] == "https://www.myhuiban.com/conference/8"
    assert found[0]["year"] == 2027


def test_myhuiban_page_is_never_taken_as_the_homepage():
    record = records()["ICISN"]
    fields = {key: value for key, value in record.items() if key not in ("schema", "source", "source_id")}
    result = candidate(source="conferencepartner", official=False, source_id=record["source_id"], **fields)
    assert not result.get("homepage")


class FakeAnswer:
    def __init__(self, body, status=200):
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = "application/json; charset=utf-8"
        self._body = body.encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_opener(pages, seen):
    def opener(request, timeout):
        seen.append(request.full_url)
        assert "CFPTracker" in request.get_header("User-agent")
        status, body = pages.get(request.full_url, (404, ""))
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "x", Message(), io.BytesIO(b""))
        return FakeAnswer(body, status)
    return opener


def client(pages, seen):
    return PoliteClient(cache_dir=None, min_delay=0, sleep=lambda _: None, retries=0,
                        opener=fake_opener(pages, seen))


def api_page(rows, page, total_pages):
    return json.dumps({"code": 200, "message": "Success", "request_id": "t",
                       "data": {"conferences": rows,
                                "pagination": {"total": 0, "page": page, "per_page": 100,
                                               "total_pages": total_pages}}})


def later_row(ident, deadline):
    return {"id": ident, "short_name": f"LATE{ident}", "full_name": "Later Conference",
            "submission_date": deadline, "conference_date": "2027-11-02", "location": "Hanoi, Vietnam",
            "fields": ["ai"], "detail_page": f"https://www.myhuiban.com/conference/{ident}"}


def test_fetch_reads_snapshot_then_the_api_after_its_last_deadline(tmp_path):
    last = max(row["submission_date"] for row in SNAPSHOT["conferences"])
    seen = []
    pages = {
        SMALL["snapshot_url"]: (200, SNAPSHOT_TEXT),
        cp.api_url(SMALL, last, 1): (200, api_page([later_row(90001, "2027-09-01")], 1, 2)),
        cp.api_url(SMALL, last, 2): (200, api_page([later_row(90002, "2027-09-15")], 2, 2)),
    }
    result = cp.fetch(SMALL, client=client(pages, seen), api_client=client(pages, seen),
                      out_root=tmp_path, today=TODAY)
    assert result["path"], result
    assert result["records"] == len(SNAPSHOT["conferences"]) + 2
    lines = Path(result["path"]).read_text(encoding="utf-8").splitlines()
    assert any('"LATE90002"' in line for line in lines)
    assert "complete" in result["log"][1]
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(seen[-1]).query)
    assert query["submission_date_start"] == [last] and query["page"] == ["2"]


def test_api_refusal_keeps_the_snapshot(tmp_path):
    seen = []
    pages = {SMALL["snapshot_url"]: (200, SNAPSHOT_TEXT)}
    result = cp.fetch(SMALL, client=client(pages, seen), api_client=client(pages, seen),
                      out_root=tmp_path, today=TODAY)
    assert result["path"] and result["records"] == len(SNAPSHOT["conferences"])
    assert "API stopped at page 1" in result["log"][1]


def test_api_budget_is_respected(tmp_path):
    last = max(row["submission_date"] for row in SNAPSHOT["conferences"])
    settings = dict(SMALL, api_max_pages=1)
    seen = []
    pages = {
        settings["snapshot_url"]: (200, SNAPSHOT_TEXT),
        cp.api_url(settings, last, 1): (200, api_page([later_row(90001, "2027-09-01")], 1, 5)),
    }
    result = cp.fetch(settings, client=client(pages, seen), api_client=client(pages, seen),
                      out_root=tmp_path, today=TODAY)
    assert "budget of 1 pages" in result["log"][1]
    assert sum("/api/conferences" in url for url in seen) == 1


def test_nothing_is_written_when_both_fail(tmp_path):
    seen = []
    result = cp.fetch(SMALL, client=client({}, seen), api_client=client({}, seen),
                      out_root=tmp_path, today=TODAY)
    assert result["path"] is None and result["error"]
    assert not (tmp_path / "conferencepartner").exists()


def test_short_or_broken_snapshot_is_not_used(tmp_path):
    seen = []
    small = json.dumps(dict(SNAPSHOT, conferences=SNAPSHOT["conferences"][:3]))
    result = cp.fetch(SETTINGS, client=client({SETTINGS["snapshot_url"]: (200, small)}, seen),
                      out_root=tmp_path, use_api=False, today=TODAY)
    assert result["path"] is None and "fewer than" in result["log"][0]
    result = cp.fetch(SETTINGS, client=client({SETTINGS["snapshot_url"]: (200, "<html>")}, seen),
                      out_root=tmp_path, use_api=False, today=TODAY)
    assert result["path"] is None and "unreadable" in result["log"][0]


def test_a_run_far_shorter_than_the_last_file_is_not_written(tmp_path):
    folder = tmp_path / "conferencepartner"
    folder.mkdir()
    (folder / "2026-12-10.jsonl").write_text("{}\n" * 100, encoding="utf-8")
    seen = []
    settings = SMALL
    result = cp.fetch(settings, client=client({settings["snapshot_url"]: (200, SNAPSHOT_TEXT)}, seen),
                      out_root=tmp_path, use_api=False, today=TODAY)
    assert result["path"] is None and "below" in result["error"]
    assert sorted(path.name for path in folder.iterdir()) == ["2026-12-10.jsonl"]


def test_every_field_label_is_in_the_source_topic_map():
    import yaml
    from pipeline.normalize.text import fold
    known = {fold(label) for label in yaml.safe_load((REPO / "data" / "taxonomy" / "source_topic_map.yaml")
                                                     .read_text(encoding="utf-8"))}
    assert {fold(label) for label in SETTINGS["fields"].values()} <= known
