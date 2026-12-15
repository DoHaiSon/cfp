"""Records of track venues join the edition of their event (``extra.track_of``).

OpenReview opens one venue per call for some workshops:
``thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro`` for full papers and
``.../CVPath-Vision4Neuro-Short-Papers-And-Abstracts`` for short papers. When
the adapter reads the second without the first, it keeps the record under the
workshop's acronym and names the workshop's venue in ``extra.track_of``. The
normalizer joins it to the workshop's edition when any source has that
edition, as a track that never gives the edition's main deadline, and keeps it
as an edition of its own otherwise.
"""

import json
import shutil

import pytest

from pipeline.adapters import openreview
from pipeline.normalize import build, dedupe

from .conftest import TAXONOMY, candidate

CVPATH = "thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro"
SHORT = CVPATH + "-Short-Papers-And-Abstracts"
NAME = "Vision for Biomedical Discovery (CVPath+Vision4Neuro)"
SHORT_REF = "openreview:" + SHORT


def short_track_record():
    """The short-papers record as the adapter writes it without its workshop's record."""
    record = openreview.raw_record(
        "openreview", SHORT, "2026-12-15T00:00:00Z", acronym="CVPath-Vision4Neuro-Short-Papers-And-Abstracts",
        year=2027, name=NAME + " - Short Papers and Extended Abstracts", kind="workshop", parent="WACV 2027",
        homepage="https://cvpath-vision4neuro.github.io/wacv2027",
        milestones=[openreview.milestone("submission", "Submission deadline (OpenReview)", "2026-11-14T11:59:00Z")],
        venue_id=SHORT)
    (record,) = openreview.fold_tracks([record], [CVPATH, SHORT])
    assert record["extra"]["track_of"] == CVPATH
    return record


def workshop_openreview_record(fetched_at="2026-12-01T00:00:00Z"):
    """The workshop's own OpenReview record, as the adapter wrote it in an earlier run."""
    return openreview.raw_record(
        "openreview", CVPATH, fetched_at, acronym="CVPath-Vision4Neuro at WACV", year=2027, name=NAME,
        kind="workshop", parent="WACV 2027", homepage="https://cvpath-vision4neuro.github.io/wacv2027",
        milestones=[openreview.milestone("submission", "Submission deadline (OpenReview)", "2026-10-17T11:59:00Z")],
        venue_id=CVPATH)


def wacv_record():
    """WACV 2027 itself, from an aggregator."""
    return {"schema": "cfp.raw/1", "source": "aideadlines", "source_id": "wacv27",
            "fetched_at": "2026-12-15T00:00:00Z", "acronym": "WACV", "year": 2027,
            "name": "IEEE/CVF Winter Conference on Applications of Computer Vision",
            "homepage": "https://wacv.thecvf.com/", "start": "2027-01-04", "end": "2027-01-08",
            "location": "Orlando, USA",
            "milestones": [{"type": "submission", "label": "Paper Submission Deadline", "at": "2026-07-11T23:59:00Z",
                            "track": "main"}]}


def run(tmp_path, files):
    """Full normalizer run over ``files``: ``{"<source>/<date>.jsonl": [records]}``."""
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    (data / "overrides").mkdir()
    for name, records in files.items():
        path = data / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
    return build.run(tmp_path, generated_at="2026-12-15T00:00:00Z", write=False)


def edition_of(result, ref):
    (detail,) = [detail for detail in result["editions"].values()
                 if ref in {source["ref"] for source in detail["sources"]}]
    index = next(entry for entry in result["index"]["editions"] if entry["id"] == detail["id"])
    return detail, index


def test_track_joins_workshop_record_of_an_earlier_run(tmp_path):
    """The workshop's record has another acronym spelling; its venue id finds it."""
    result = run(tmp_path, {"openreview/2026-12-01.jsonl": [workshop_openreview_record()],
                            "openreview/2026-12-15.jsonl": [short_track_record()],
                            "aideadlines/2026-12-15.jsonl": [wacv_record()]})
    detail, index = edition_of(result, SHORT_REF)
    assert {source["ref"] for source in detail["sources"]} == {SHORT_REF, "openreview:" + CVPATH}
    assert len(result["index"]["editions"]) == 2
    assert index["parent_id"] == "wacv-2027"
    assert index["name"] == NAME
    tracks = {track["id"]: track["milestones"] for track in detail["tracks"]}
    assert set(tracks) == {"main", "short papers and abstracts"}
    # The short-paper call is a secondary track: the index keeps the main papers' deadline.
    assert [(m["track"], m["type"], m["at"]) for m in index["milestones"]] == [
        ("main", "submission", "2026-10-17T11:59:00+00:00")]
    (entry,) = detail["provenance"]["tracks_of"]
    assert entry == {"ref": SHORT_REF, "track_of": CVPATH, "tracks": ["short papers and abstracts"],
                     "method": "venue_id", "parent_refs": ["openreview:" + CVPATH]}
    assert result["coverage"]["missing"] == []


def test_track_joins_workshop_from_another_source_by_acronym_and_year(tmp_path):
    """Another source lists the workshop under its acronym, with a name and site too different to merge alone."""
    listing = {"schema": "cfp.raw/1", "source": "wikicfp", "source_id": "203051", "fetched_at": "2026-12-15T00:00:00Z",
               "acronym": "CVPath-Vision4Neuro", "year": 2027, "kind": "workshop",
               "name": "Computational Pathology and Vision for Neuroscience Workshop @ WACV 2027",
               "homepage": "https://example.org/cvpath", "start": "2027-01-04", "end": "2027-01-05",
               "milestones": [{"type": "submission", "label": "Submission Deadline", "at": "Oct 16, 2026",
                               "track": "main"},
                              {"type": "notification", "label": "Notification Due", "at": "Oct 30, 2026",
                               "track": "main"}]}
    result = run(tmp_path, {"openreview/2026-12-15.jsonl": [short_track_record()],
                            "wikicfp/2026-12-15.jsonl": [listing]})
    assert len(result["index"]["editions"]) == 1
    detail, index = edition_of(result, SHORT_REF)
    assert {source["ref"] for source in detail["sources"]} == {SHORT_REF, "wikicfp:203051"}
    # The workshop's own record names the edition, not its track's record.
    assert index["name"].startswith("Computational Pathology")
    assert index["start"] == "2027-01-04"
    assert {m["track"] for m in index["milestones"]} == {"main"}
    assert next(m for m in index["milestones"] if m["type"] == "submission")["at"].startswith("2026-10-16")
    assert {track["id"] for track in detail["tracks"]} == {"main", "short papers and abstracts"}
    assert detail["provenance"]["tracks_of"][0]["method"] == "acronym_year"


def test_track_without_its_workshop_is_kept_as_its_edition(tmp_path):
    """No source has the workshop: the track record stands for it, under its host conference."""
    result = run(tmp_path, {"openreview/2026-12-15.jsonl": [short_track_record()],
                            "aideadlines/2026-12-15.jsonl": [wacv_record()]})
    assert sorted(entry["id"] for entry in result["index"]["editions"]) == ["cvpathvision4neuro-2027", "wacv-2027"]
    detail, index = edition_of(result, SHORT_REF)
    assert index["id"] == "cvpathvision4neuro-2027"
    assert index["kind"] == "workshop" and index["parent_id"] == "wacv-2027"
    assert index["name"] == NAME
    # tracks.yaml makes a short-paper call secondary: the detail lists it, but it
    # is not shown as the deadline of the workshop, whose own call is unknown.
    assert index["milestones"] == []
    assert [(track["id"], [m["at"] for m in track["milestones"]]) for track in detail["tracks"]] == [
        ("short papers and abstracts", ["2026-11-14T11:59:00+00:00"])]
    (entry,) = detail["provenance"]["tracks_of"]
    assert (entry["method"], entry["parent_refs"]) == ("none", [])
    wacv = next(entry for entry in result["index"]["editions"] if entry["id"] == "wacv-2027")
    assert [(m["track"], m["at"]) for m in wacv["milestones"]] == [("main", "2026-07-11T23:59:00+00:00")]
    assert "tracks_of" not in result["editions"]["wacv-2027"]["provenance"]


def test_track_milestones_never_feed_the_main_track():
    """A date of a track record's own call that its adapter left under main goes to its track."""
    raw = workshop_openreview_record()
    raw["source_id"] = raw["extra"]["venue_id"] = SHORT
    raw["extra"]["track_of"] = CVPATH
    track = candidate(official=False, **raw)
    assert track["track_of"] == CVPATH and track["venue_id"] == SHORT
    assert {m["track"] for m in track["milestones"]} == {"short papers and abstracts"}
    assert dedupe.track_only(track)


def cluster_of(*records):
    return [candidate(official=False, **record) for record in records]


def test_attach_by_shared_signals_and_reviewer_block():
    """A spelling that holds the acronym plus a shared site joins; a reviewer's "different" keeps them apart."""
    track = cluster_of(short_track_record())
    listing = cluster_of({"source": "wikicfp", "source_id": "203051", "fetched_at": "2026-12-15T00:00:00Z",
                          "acronym": "CVPath+Vision4Neuro@WACV", "year": 2027, "name": "Another title entirely",
                          "homepage": "https://cvpath-vision4neuro.github.io/wacv2027/", "milestones": []})
    other = cluster_of({"source": "wikicfp", "source_id": "1", "fetched_at": "2026-12-15T00:00:00Z",
                        "acronym": "CVPR", "year": 2027, "name": "Computer Vision and Pattern Recognition",
                        "milestones": []})
    clusters = dedupe.attach_tracks([track, listing, other])
    assert sorted(len(cluster) for cluster in clusters) == [1, 2]
    assert track[0]["track_attach"]["method"] == "signals"
    assert track[0]["track_attach"]["parent_refs"] == ["wikicfp:203051"]

    track = cluster_of(short_track_record())
    clusters = dedupe.attach_tracks([track, listing, other], different_pairs=[(SHORT_REF, "wikicfp:203051")])
    assert len(clusters) == 3
    assert track[0]["track_attach"]["method"] == "none"


def test_two_fitting_parents_leave_the_track_alone():
    track = cluster_of(short_track_record())
    first = cluster_of({"source": "wikicfp", "source_id": "1", "fetched_at": "2026-12-15T00:00:00Z",
                        "acronym": "CVPath-Vision4Neuro", "year": 2027, "name": "One", "milestones": []})
    second = cluster_of({"source": "edas", "source_id": "2", "fetched_at": "2026-12-15T00:00:00Z",
                         "acronym": "CVPath-Vision4Neuro", "year": 2027, "name": "Two", "milestones": []})
    clusters = dedupe.attach_tracks([track, first, second])
    assert len(clusters) == 3
    assert track[0]["track_attach"]["method"] == "ambiguous"


@pytest.mark.parametrize("year", [2026, 2028])
def test_other_years_are_not_parents(year):
    track = cluster_of(short_track_record())
    listing = cluster_of({"source": "wikicfp", "source_id": "1", "fetched_at": "2026-12-15T00:00:00Z",
                          "acronym": "CVPath-Vision4Neuro", "year": year, "name": NAME, "milestones": []})
    assert len(dedupe.attach_tracks([track, listing])) == 2
