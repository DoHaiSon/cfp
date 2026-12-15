"""Commitment deadlines of ARR conferences are not their paper deadlines.

EMNLP 2026 took papers through ACL Rolling Review until 2026-05-25 and their
commitment until 2026-08-02 AoE. OpenReview's EMNLP/2026/Conference form is
the commitment form, so it gives 2026-08-03 11:59 UTC as the submission
deadline; ai-deadlines and ccfddl label that date as the commitment deadline.
"""

import json
import shutil

from pipeline.normalize import build, history
from pipeline.normalize.extract import read_milestones

from .conftest import FIXTURES, TAXONOMY, candidate

PAPER = {"type": "submission", "label": "Paper submission deadline", "at": "2026-05-25 23:59:59", "timezone": "AoE"}
COMMITMENT = {"label": "EMNLP commitment deadline", "at": "2026-08-02 23:59:59", "timezone": "AoE"}
OPENREVIEW = {"type": "submission", "label": "Submission deadline (OpenReview)", "at": "2026-08-03T11:59:00Z",
              "timezone": "UTC", "track": "main"}


def aideadlines(*milestones):
    return candidate(source="aideadlines", official=False, source_id="emnlp26", acronym="EMNLP", year=2026,
                     milestones=list(milestones))


def openreview(*milestones):
    return candidate(source="openreview", official=True, source_id="EMNLP/2026/Conference", acronym="EMNLP",
                     year=2026, kind="conference", milestones=list(milestones),
                     fetched_at="2026-12-02T00:00:00Z")


def grouped(cluster):
    return build.retype_commitments(build.merge_track_spellings(history.observations(cluster)), cluster)


def test_a_label_that_names_a_commitment_types_the_date_other():
    got = read_milestones({"milestones": [
        PAPER, COMMITMENT,
        # ccfddl types the commitment as a submission of a second cycle.
        {"type": "submission", "label": "deadline: Commitment deadline for papers with ARR reviews",
         "at": "2026-08-02 23:59:59", "timezone": "UTC-12", "track": "cycle 2"},
        # The decision for committed papers stays a notification.
        {"type": "notification", "label": "decision_deadline: NAACL commitment after ARR meta-reviews",
         "at": "2026-08-20 23:59:59", "timezone": "UTC-12", "track": "cycle 2"},
    ]}, False)
    by_key = {(m["track"], m["type"]): m for m in got}
    assert by_key[("main", "submission")]["at"].startswith("2026-05-25")
    assert by_key[("main", "submission")]["alternatives"] == []
    assert by_key[("main", "other")]["raw_type"] == "EMNLP commitment deadline"
    assert by_key[("cycle 2", "other")]["raw_type"].startswith("deadline: Commitment")
    assert ("cycle 2", "submission") not in by_key
    assert ("cycle 2", "notification") in by_key


def test_candidate_lists_its_commitment_dates():
    assert aideadlines(PAPER, COMMITMENT)["commitment_dates"] == ["2026-08-02T23:59:59-12:00"]
    assert aideadlines(PAPER)["commitment_dates"] == []


def test_openreview_commitment_form_yields_to_the_paper_deadline():
    cluster = [aideadlines(PAPER, COMMITMENT), openreview(OPENREVIEW)]
    result, retyped = grouped(cluster)
    assert [item["source"] for item in result[("main", "submission")]] == ["aideadlines"]
    moved = [item for item in result[("main", "other")] if item["source"] == "openreview"]
    assert [item["at"] for item in moved] == ["2026-08-03T11:59:00+00:00"]
    assert moved[0]["raw_type"] == "Commitment deadline"
    assert retyped == [{"track": "main", "type": "submission", "new_type": "other", "at": "2026-08-03T11:59:00+00:00",
                        "reason": "commitment_deadline", "refs": ["openreview:EMNLP/2026/Conference"],
                        "sources": ["openreview"], "matched": ["aideadlines:emnlp26"]}]
    line = history.timeline(result[("main", "submission")], "submission")
    assert line["current"]["at"].startswith("2026-05-25")


def test_commitment_label_of_another_track_counts():
    # ccfddl puts the ARR deadline and the commitment in "cycle" tracks, and
    # only OpenReview gives a main-track submission.
    ccfddl = candidate(source="ccfddl", official=False, source_id="emnlp26", acronym="EMNLP", year=2026,
                       milestones=[dict(PAPER, track="cycle 1", label="deadline: ARR Submission"),
                                   dict(COMMITMENT, type="submission", track="cycle 2",
                                        label="deadline: Commitment deadline for papers reviewed by ARR")])
    result, retyped = grouped([ccfddl, openreview(OPENREVIEW)])
    assert ("main", "submission") not in result
    assert [entry["matched"] for entry in retyped] == [["ccfddl:emnlp26"]]


def test_without_a_commitment_label_the_official_date_stays():
    cluster = [aideadlines(PAPER), openreview(OPENREVIEW)]
    result, retyped = grouped(cluster)
    assert retyped == []
    assert {item["source"] for item in result[("main", "submission")]} == {"aideadlines", "openreview"}


def test_without_an_earlier_paper_deadline_the_date_stays():
    # Nothing else gives a paper deadline, so the edition keeps this one.
    cluster = [aideadlines(COMMITMENT), openreview(OPENREVIEW)]
    result, retyped = grouped(cluster)
    assert retyped == []
    assert [item["source"] for item in result[("main", "submission")]] == ["openreview"]


def test_a_date_weeks_away_from_the_commitment_is_not_moved():
    cluster = [aideadlines(PAPER, COMMITMENT), openreview(dict(OPENREVIEW, at="2026-07-20T11:59:00Z"))]
    _, retyped = grouped(cluster)
    assert retyped == []


def test_full_run_keeps_the_paper_deadline_and_records_the_move(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    shutil.copytree(FIXTURES / "tracks" / "raw", data / "raw")
    (data / "overrides").mkdir()
    path = data / "raw" / "aideadlines" / "2026-12-15.jsonl"
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if record["source_id"] == "emnlp26":
            record["milestones"].append({"at": "2026-08-02 23:59:59", "label": "EMNLP commitment deadline",
                                         "previous": [], "source_type": "commitment_deadline", "status": None,
                                         "timezone": "AoE", "track": "main", "type": None})
        lines.append(json.dumps(record))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # An earlier run stored the move to the commitment date as a change.
    (data / "state").mkdir()
    (data / "state" / "history.json").write_text(json.dumps({"emnlp-2026": {"main/submission": [
        {"old": "2026-05-25T23:59:59-12:00", "new": "2026-08-03T11:59:00+00:00", "detected_at": "2026-12-01T00:00:00Z",
         "source": "openreview", "kind": "source_change"}]}}), encoding="utf-8")

    result = build.run(tmp_path, generated_at="2026-12-15T00:00:00Z")
    detail = result["editions"]["emnlp-2026"]
    main = next(track["milestones"] for track in detail["tracks"] if track["id"] == "main")
    submission = next(m for m in main if m["type"] == "submission")
    assert submission["at"].startswith("2026-05-25")
    assert submission["history"] == []
    assert [source["source"] for source in submission["sources"]] == ["aideadlines"]
    assert any(m["type"] == "other" and m["at"] == "2026-08-03T11:59:00+00:00" for m in main)
    retyped = detail["provenance"]["milestones_retyped"]
    assert [(entry["at"], entry["sources"], entry["reason"]) for entry in retyped] == [
        ("2026-08-03T11:59:00+00:00", ["openreview"], "commitment_deadline")]
