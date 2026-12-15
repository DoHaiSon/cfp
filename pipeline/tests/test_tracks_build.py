"""End-to-end run: the tracks of one conference end up in one edition.

The fixture holds EMNLP 2026 as ai-deadlines and OpenReview publish it: the
main conference and its Industry and System Demonstrations tracks as separate
listings, with names such as "EMNLP 2026 Industry Track" and titles such as
"EMNLP 2026 Demo". They must make one edition with several tracks, not one
edition per track and not a workshop of the main conference.
"""

import json
import shutil

import jsonschema
import pytest

from pipeline.normalize import build

from .conftest import FIXTURES, REPO, TAXONOMY

TRACK_FIXTURES = FIXTURES / "tracks" / "raw"


@pytest.fixture()
def tracks_run(tmp_path):
    """Full pipeline run over the EMNLP track listings alone."""
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    shutil.copytree(TRACK_FIXTURES, data / "raw")
    (data / "overrides").mkdir()
    return build.run(tmp_path, generated_at="2026-12-15T00:00:00Z")


def raw_refs():
    refs = set()
    for path in TRACK_FIXTURES.glob("*/*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                refs.add(f"{record['source']}:{record['source_id']}")
    return refs


def test_fixture_records_match_raw_schema():
    raw_schema = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))
    for path in TRACK_FIXTURES.glob("*/*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                jsonschema.validate(json.loads(line), raw_schema)


def test_emnlp_tracks_are_one_edition(tracks_run):
    editions = tracks_run["index"]["editions"]
    assert [edition["id"] for edition in editions] == ["emnlp-2026"]
    edition = editions[0]
    assert edition["kind"] == "conference" and edition["parent_id"] is None
    assert (edition["start"], edition["end"]) == ("2026-10-24", "2026-10-29")
    assert edition["country"]["value"] == "HU"

    detail = tracks_run["editions"]["emnlp-2026"]
    assert {source["ref"] for source in detail["sources"]} == raw_refs()
    # "industry" (ai-deadlines) and "Industry Track" (OpenReview) are one
    # track, and so are "system-demonstrations" and "System Demonstration".
    tracks = {track["id"]: track["milestones"] for track in detail["tracks"]}
    assert list(tracks) == ["main", "industry", "system demonstration"]
    assert {(m["type"], m["at"][:10]) for m in tracks["industry"]} == {
        ("submission", "2026-06-17"), ("camera_ready", "2026-08-30")}
    demo_submission = next(m for m in tracks["system demonstration"] if m["type"] == "submission")
    assert {source["source"] for source in demo_submission["sources"]} == {"aideadlines", "openreview"}
    main = tracks["main"]
    assert {milestone["type"] for milestone in main} >= {"submission", "notification", "camera_ready"}
    # The index keeps the main track's milestones.
    assert {milestone["track"] for milestone in edition["milestones"]} == {"main"}


def test_emnlp_tracks_lose_no_record(tracks_run):
    coverage = tracks_run["coverage"]
    assert coverage["missing"] == []
    assert coverage["published_refs"] == coverage["raw_refs"] == len(raw_refs())
    assert not [entry for entry in tracks_run["queue"]["items"] if entry["kind"] == "possible_duplicate"]


def test_track_key():
    from pipeline.normalize.build import track_key

    assert track_key("industry") == track_key("Industry Track") == "industry"
    assert track_key("system-demonstrations") == track_key("System Demonstration")
    assert track_key("demo track") == track_key("demos") == track_key("demo")
    assert track_key("cycle 1") != track_key("cycle 10")
    assert track_key("earliest track") != track_key("latest track")
    assert track_key("conference abstracts") != track_key("abstracts")
    assert track_key("main") == "main"
