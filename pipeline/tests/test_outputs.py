"""End-to-end run over the fixture data: schemas, coverage and review queue."""

import json
from pathlib import Path

import jsonschema
import pytest

from .conftest import FIXTURES, REPO

SCHEMAS = REPO / "schemas"


def schema(name):
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def test_public_files_match_schemas(fixture_run):
    jsonschema.validate(fixture_run["index"], schema("index.schema.json"))
    jsonschema.validate(fixture_run["rankings"], schema("rankings.schema.json"))
    jsonschema.validate(fixture_run["topics"], schema("topics.schema.json"))
    edition_schema = schema("edition.schema.json")
    for detail in fixture_run["editions"].values():
        jsonschema.validate(detail, edition_schema)


def test_written_files_match_returned_data(fixture_run):
    public = fixture_run["root"] / "data" / "public"
    assert json.loads((public / "index.json").read_text())["editions"] == fixture_run["index"]["editions"]
    assert len(list((public / "editions").glob("*.json"))) == len(fixture_run["index"]["editions"])


def test_raw_fixtures_match_raw_schema():
    raw_schema = schema("raw_record.schema.json")
    for path in (FIXTURES / "raw").glob("*/*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                jsonschema.validate(json.loads(line), raw_schema)


def test_no_raw_record_is_lost(fixture_run):
    coverage = fixture_run["coverage"]
    assert coverage["missing"] == []
    assert coverage["published_refs"] + coverage["queued_refs"] == coverage["raw_refs"]


def by_id(fixture_run):
    return {edition["id"]: edition for edition in fixture_run["index"]["editions"]}


def test_expected_editions(fixture_run):
    editions = by_id(fixture_run)
    assert "icca-2026" in editions and len([key for key in editions if key.startswith("icca")]) == 1
    assert "tritonnext-2027" in editions and len([key for key in editions if key.startswith("tritonnext")]) == 1
    icassp = editions["icassp-2027"]
    submission = next(m for m in icassp["milestones"] if m["type"] == "submission")
    assert submission == {"type": "submission", "track": "main", "at": "2026-09-23T23:59:00-12:00",
                          "status": "confirmed", "extended_count": 1}
    assert icassp["rank_latest"] == {"source": "ICORE2026", "rank": "B", "match": "exact_acronym"}
    # Topics come from the FoR code of the matched ICORE row (4006).
    assert icassp["topics"]["method"] == "ranking_for"
    assert "signal-processing" in icassp["topics"]["value"] and "graphics" not in icassp["topics"]["value"]
    provenance = fixture_run["editions"]["icassp-2027"]["provenance"]["topics"]
    assert provenance["field_of_research"] == {"source": "ICORE2026", "codes": ["4006"]}
    assert editions["icca-2026"]["country"]["value"] == "TR"
    assert editions["wcnc-2027"]["country"] == {"value": "US", "status": "resolved", "method": "override"}
    assert editions["euspico-2027"]["country"]["status"] == "ambiguous"
    assert "journal" in editions["jsacsi-2027"]["flags"]
    # A placeholder deadline drops that milestone, not the edition.
    assert editions["place-2027"]["flags"] == []
    assert editions["place-2027"]["start"] == "2027-05-05"
    assert "test_or_mockup" in editions["iwsc-2027"]["flags"]
    assert editions["wsa-2027"]["parent_id"] == "icassp-2027"
    assert editions["spcom-2027"]["acronym"] == "SPCOM"


def test_placeholder_milestone_dropped(fixture_run):
    detail = fixture_run["editions"]["place-2027"]
    assert detail["milestones"] == [] and detail["tracks"] == []
    assert detail["provenance"]["milestones_dropped"] == [
        {"at": "2037-12-31T23:59:00-12:00", "reason": "placeholder", "refs": ["edas:105"], "sources": ["edas"],
         "track": "main", "type": "submission"}]
    entries = [entry for entry in fixture_run["queue"]["items"] if entry["kind"] == "milestone_dropped"]
    assert [entry["edition_id"] for entry in entries] == ["place-2027"]
    assert entries[0]["id"] in detail["review"]
    assert fixture_run["editions"]["icassp-2027"]["provenance"]["milestones_dropped"] == []


def test_placeholder_kept_out_of_history(fixture_root):
    """A source that replaces a placeholder with a real date shows no change."""
    from pipeline.normalize import build
    record = {"schema": "cfp.raw/1", "source": "edas", "source_id": "105", "fetched_at": "2026-12-08T00:00:00Z",
              "title": "PLACE 2027", "acronym": "PLACE", "year": 2027, "name": "Placeholder Conference on Systems",
              "location": "Hanoi, Vietnam", "when": "May 5-7, 2027",
              "milestones": [{"label": "Paper submission", "at": "2027-01-20"}]}
    with (fixture_root / "data" / "raw" / "edas" / "2026-12-08.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("\n" + json.dumps(record) + "\n")
    result = build.run(fixture_root, generated_at="2026-12-15T00:00:00Z")
    detail = result["editions"]["place-2027"]
    submission = detail["tracks"][0]["milestones"][0]
    assert submission["at"].startswith("2027-01-20") and submission["history"] == []
    assert detail["provenance"]["milestones_dropped"][0]["at"] == "2037-12-31T23:59:00-12:00"


def test_extension_history_in_detail(fixture_run):
    detail = fixture_run["editions"]["spcom-2027"]
    submission = next(m for m in detail["tracks"][0]["milestones"] if m["type"] == "submission")
    assert submission["extended_count"] == 1
    assert submission["history"][0]["old"] == "2027-02-08T23:59:00-12:00"
    assert submission["history"][0]["new"] == "2027-02-22T23:59:00-12:00"


def test_review_queue(fixture_run):
    kinds = {}
    for entry in fixture_run["queue"]["items"]:
        kinds.setdefault(entry["kind"], []).append(entry)
    assert len(kinds["possible_duplicate"]) == 1
    assert len(kinds["unparsed_record"]) == 1
    assert {entry.get("edition_id") for entry in kinds["country_ambiguous"]} >= {"euspico-2027"}
    for entries in kinds.values():
        for entry in entries:
            assert entry["override_yaml"].strip()


def test_override_clears_queue_entry(fixture_root):
    from pipeline.normalize import build
    (fixture_root / "data" / "overrides" / "vienna.yaml").write_text(
        "- edition: euspico-2027\n  country: AT\n  city: Vienna\n", encoding="utf-8")
    result = build.run(fixture_root, generated_at="2026-12-15T00:00:00Z")
    editions = {edition["id"]: edition for edition in result["index"]["editions"]}
    assert editions["euspico-2027"]["country"]["value"] == "AT"
    assert not [entry for entry in result["queue"]["items"]
                if entry["kind"].startswith("country") and "euspico" in entry["summary"]]


def test_quality_report(fixture_run):
    assert "| Editions with a resolved country |" in fixture_run["quality"]
    assert "| Possible duplicate | 1 |" in fixture_run["issue"]
    assert "```yaml" not in fixture_run["issue"] and "data/overrides/" not in fixture_run["issue"]


def test_history_reported_by_source_matches_schema():
    """A date the source itself says it replaced keeps ``reported_by_source``."""
    from pipeline.normalize import history

    item = schema("edition.schema.json")
    for key in ("properties", "tracks", "items", "properties", "milestones", "items", "properties", "history"):
        item = item[key]
    observed = [{"observed_at": "2026-12-15T00:00:00Z", "at": "2027-01-20T23:59:00-12:00", "source": "wikicfp",
                 "official": False, "previous": ["2027-01-10T23:59:00-12:00"]}]
    line = history.timeline(observed, "submission")
    assert line["history"] and line["history"][0]["reported_by_source"] is True
    jsonschema.validate(line["history"], item)
