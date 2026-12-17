"""Held editions read under older page rules are read once more."""

import json
import shutil
from datetime import date

from pipeline.adapters import official_pages as official
from pipeline.normalize import build
from pipeline.tests.conftest import TAXONOMY
from pipeline.tests.test_official_pages import FakeClient, ICCAIS_REFERENCE, ICCAIS_SERIES, ICCAIS_SITE

TODAY = date(2026, 12, 17)
# The ICCAIS 2026 record as the run of 2026-12-17 08:05 stored it, before the
# rules read "Nov.22-25, 2026 @ KitaKyushu, Japan" and skipped news lines.
OLD_ICCAIS = {
    "schema": "cfp.raw/1", "source": "official", "source_id": "iccais-2026", "fetched_at": "2026-12-17T08:05:37Z",
    "acronym": "ICCAIS", "year": 2026, "title": "ICCAIS 2026", "kind": "conference",
    "name": "International Conference on Control, Automation and Information Sciences",
    "source_url": "https://iccais.info/2026", "homepage": "https://iccais.info/2026",
    "location": None, "when": "23-26 November 2026", "city": None, "country": None, "start": None, "end": None,
    "milestones": [
        {"at": "Aug. 19, 2026", "label": "Call for Papers, Submission, and Plenary/Invited talk details have been updated",
         "previous": [], "status": None, "timezone": None, "track": "main", "type": "submission"},
        {"at": "July 22, 2026", "label": "Call for Papers, Submission, Registration, and Sponsors have been updated",
         "previous": [], "status": None, "timezone": None, "track": "main", "type": "registration"}],
    "extra": {"found": ["important_dates", "when_edition"], "pages_read": [{"status": 200, "url": "https://iccais.info/2026"}],
              "series": "iccais", "series_kind": "conference", "venue": None},
}
HELD_ICCAIS = [{"id": "iccais-2026", "acronym": "ICCAIS", "year": 2026, "start": "2026-11-23", "end": "2026-11-26",
                "name": OLD_ICCAIS["name"], "homepage": "https://iccais.info/2026"}]
ICCAIS_PAGES = {"https://iccais.info/": (200, ICCAIS_SERIES), "https://iccais.info/2026": (200, ICCAIS_SITE)}


def write_records(folder, name, records):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")


def gap_record(edition_id, year, fetched_at, rules=None):
    extra = {"edition_id": edition_id}
    if rules is not None:
        extra["page_rules"] = rules
    return {"source_id": edition_id, "year": year, "fetched_at": fetched_at, "extra": extra}


def test_stale_records_take_the_newest_record_of_this_year_or_later(tmp_path):
    folder = tmp_path / "official"
    write_records(folder, "2026-12-15.jsonl", [
        gap_record("old-2027", 2027, "2026-12-15T01:00:00Z"),
        gap_record("redone-2027", 2027, "2026-12-15T01:00:00Z"),
        gap_record("past-2025", 2025, "2026-12-15T01:00:00Z"),
    ])
    write_records(folder, "2026-12-17.jsonl", [
        OLD_ICCAIS,
        gap_record("redone-2027", 2027, "2026-12-17T01:00:00Z", rules=official.PAGE_RULES),
        gap_record("fresh-2026", 2026, "2026-12-17T01:00:00Z", rules=official.PAGE_RULES),
    ])
    stale = official.stale_records(folder, TODAY)
    assert stale == {"series": {("iccais", 2026)}, "editions": {"old-2027"}}


def test_records_carry_the_page_rules():
    result = {"source_url": "https://x.org/", "location": None, "when": None, "milestones": [], "pages": [],
              "found": []}
    edition = {"id": "x-2027", "acronym": "X", "year": 2027}
    assert official.edition_record(edition, result, "t")["extra"]["page_rules"] == official.PAGE_RULES
    target = {"series": {"slug": "x", "acronym": "X"}, "year": 2027, "url": "https://x.org/"}
    assert official.series_record(target, result, "t")["extra"]["page_rules"] == official.PAGE_RULES


def test_reread_targets_name_the_held_year_alone():
    targets = official.reread_targets([], ICCAIS_REFERENCE, {("iccais", 2026), ("unknown", 2026)})
    assert [(item["url"], item["years"]) for item in targets] == [("https://iccais.info/", [2026])]
    assert official.reread_targets([], ICCAIS_REFERENCE, {("iccais", 2026)}, done=targets) == []
    series = [{"slug": "kse", "acronym": "KSE", "url_template": "https://kse.example/{year}/"}]
    targets = official.reread_targets(series, [], {("kse", 2027)})
    assert [(item["url"], item["years"]) for item in targets] == [("https://kse.example/2027/", [2027])]


def iccais_run(stale):
    client = FakeClient(dict(ICCAIS_PAGES))
    records, _ = official.run(client, TODAY, [], [], "2026-12-17T09:00:00Z", max_requests=20, log=lambda line: None,
                              reference=ICCAIS_REFERENCE, published=HELD_ICCAIS, stale=stale)
    return records


def test_held_iccais_2026_is_read_again_under_new_rules():
    # Held, so the reference series asks only for 2027: without the stale
    # record nothing reads 2026 again.
    assert [record["year"] for record in iccais_run(None)] == []
    records = iccais_run({"series": {("iccais", 2026)}, "editions": set()})
    assert [(record["acronym"], record["year"]) for record in records] == [("ICCAIS", 2026)]
    record = records[0]
    assert record["when"] == "Nov.22-25, 2026"
    assert record["location"] == "KitaKyushu, Japan"
    assert record["milestones"] == []
    assert record["extra"]["page_rules"] == official.PAGE_RULES


def test_iccais_2026_shows_its_dates_and_place_after_the_reread(tmp_path):
    fresh = iccais_run({"series": {("iccais", 2026)}, "editions": set()})[0]
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    (data / "overrides").mkdir()
    write_records(data / "raw" / "official", "2026-12-17.jsonl", [OLD_ICCAIS, fresh])
    result = build.run(tmp_path, generated_at="2026-12-17T09:00:00Z", write=False)
    edition = result["editions"]["iccais-2026"]
    assert (edition["start"], edition["end"]) == ("2026-11-22", "2026-11-25")
    assert edition["city"] == "KitaKyushu"
    assert edition["country"]["value"] == "JP"
    assert edition["milestones"] == []


def test_held_edition_read_under_old_rules_is_gap_filled_again():
    edition = {"id": "conf-2027", "acronym": "CONF", "year": 2027, "name": "Conference",
               "homepage": "https://conf.example/2027/", "start": "2027-06-01", "end": "2027-06-03",
               "city": "Lyon", "country": {"status": "resolved", "value": "FR"}, "confirmed": True,
               "milestones": [{"type": "submission", "at": "2027-02-01T23:59:00-12:00", "track": "main"}]}
    page = ('<html><head><title>CONF 2027</title></head><body><h1>CONF 2027</h1><p>June 1-3, 2027, Lyon, France</p>'
            '<h2>Important Dates</h2><ul><li>Paper submission: February 1, 2027</li></ul></body></html>')
    assert not [item for item in official.select_editions([edition], TODAY)]

    def visited(stale):
        client = FakeClient({edition["homepage"]: (200, page)})
        official.run(client, TODAY, [edition], [], "2026-12-17T09:00:00Z", max_requests=20, log=lambda line: None,
                     stale=stale)
        return [url for url, _ in client.log if url == edition["homepage"]]

    assert visited(None) == []
    assert visited({"series": set(), "editions": {"conf-2027"}}) == [edition["homepage"]]
