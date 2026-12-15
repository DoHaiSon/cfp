"""Track name classes, the track an edition is shown by, abstracts tracks and
listing-only dates (data/taxonomy/tracks.yaml, pipeline/normalize/tracks.py,
pipeline/normalize/history.py)."""

import json
import shutil
from datetime import datetime, timezone

import pytest

from pipeline.normalize import build, history
from pipeline.normalize.tracks import TrackRules, fold_abstract_tracks, headline_track, natural_key

from .conftest import TAXONOMY, candidate

NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def rules():
    return TrackRules(build.load_yaml(TAXONOMY / "tracks.yaml", {}))


def ms(*pairs):
    """Milestones from ``(type, date)`` pairs."""
    return [{"type": kind, "at": f"{day}T23:59:00-12:00"} for kind, day in pairs]


@pytest.mark.parametrize("name, expected", [
    ("main", "main"), ("Research Track", "main"), ("conference", "main"),
    ("cycle 1", "cycle"), ("cycle 12", "cycle"), ("conference round 2", "cycle"),
    ("research track cycle 2", "cycle"), ("phase 1", "cycle"), ("second round", "cycle"),
    ("abstracts", "abstracts"), ("conference abstracts", "abstracts"),
    ("tutorials", "secondary"), ("tutorial", "secondary"), ("workshops", "secondary"), ("demos", "secondary"),
    ("system-demonstrations", "secondary"), ("doctoral-consortium", "secondary"), ("industry", "secondary"),
    ("Industry Track", "secondary"), ("srw", "secondary"), ("challenge brats-path", "secondary"),
    ("datasets and benchmarks track cycle 1", "secondary"), ("conference ae", "secondary"),
    ("earliest track", "other"), ("latest track", "other"), ("lps", "other"),
    ("applied data science track cycle 1", "other"),
])
def test_track_classes(rules, name, expected):
    assert rules.classify(name) == expected


def test_rules_without_file_know_only_main():
    bare = TrackRules({})
    assert bare.classify("main") == "main"
    assert bare.classify("cycle 1") == bare.classify("tutorials") == "other"


def test_natural_order():
    assert sorted(["cycle 10", "cycle 2", "cycle 1"], key=natural_key) == ["cycle 1", "cycle 2", "cycle 10"]


def test_headline_is_the_next_round_to_close(rules):
    """CHES 2027 on 2026-12-15: rounds close in July, October, January and
    April; the main track (from the official page) repeats the first."""
    tracks = {
        "main": ms(("submission", "2026-07-15")),
        "cycle 1": ms(("submission", "2026-07-15")),
        "cycle 2": ms(("submission", "2026-10-15")),
        "cycle 3": ms(("submission", "2027-01-15")),
        "cycle 4": ms(("submission", "2027-04-15")),
    }
    assert headline_track(tracks, rules, NOW) == "cycle 3"
    assert headline_track(tracks, rules, datetime(2026, 7, 1, tzinfo=timezone.utc)) == "main"
    assert headline_track(tracks, rules, datetime(2026, 8, 1, tzinfo=timezone.utc)) == "cycle 2"


def test_round_open_until_its_paper_deadline(rules):
    tracks = {"cycle 1": ms(("abstract", "2026-12-10"), ("submission", "2026-12-17")),
              "cycle 2": ms(("abstract", "2027-04-10"), ("submission", "2027-04-17"))}
    assert headline_track(tracks, rules, NOW) == "cycle 1"


def test_headline_after_every_round_closed_is_the_last(rules):
    tracks = {f"cycle {number}": ms(("submission", f"2025-{number:02d}-01")) for number in range(1, 13)}
    assert headline_track(tracks, rules, NOW) == "cycle 12"


def test_main_that_repeats_the_chosen_round_keeps_its_name(rules):
    """VMCAI 2027: the official page gives the second round's date at 23:59
    without seconds, ccfddl at 23:59:59."""
    tracks = {"main": [{"type": "submission", "at": "2026-09-30T23:59:00-12:00"}],
              "cycle 1": [{"type": "submission", "at": "2026-09-23T23:59:59-12:00"}],
              "cycle 2": [{"type": "submission", "at": "2026-09-30T23:59:59-12:00"}]}
    assert headline_track(tracks, rules, NOW) == "main"


def test_rounds_of_the_research_track_lead_other_programmes(rules):
    """KDD 2027: OpenReview lists rounds of several tracks; ccfddl gives the
    first research round as main."""
    tracks = {
        "main": ms(("abstract", "2026-07-19"), ("submission", "2026-07-26")),
        "research track cycle 1": ms(("submission", "2026-07-20")),
        "research track cycle 2": ms(("submission", "2027-01-19")),
        "applied data science track cycle 2": ms(("submission", "2027-01-10")),
        "datasets and benchmarks track cycle 2": ms(("submission", "2026-12-20")),
    }
    assert headline_track(tracks, rules, NOW) == "research track cycle 2"


def test_round_without_dates_does_not_hide_the_dated_ones(rules):
    tracks = {"main": ms(("notification", "2026-01-30")),
              "cycle 1": ms(("submission", "2025-10-06")), "cycle 2": ms(("submission", "2026-01-25"))}
    assert headline_track(tracks, rules, NOW) == "cycle 2"


def test_secondary_programmes_never_stand_for_the_edition(rules):
    assert headline_track({"tutorials": ms(("submission", "2027-01-10"))}, rules, NOW) is None
    assert headline_track({"workshops": ms(("submission", "2027-01-10")),
                           "industry": ms(("submission", "2027-01-11")),
                           "abstracts": ms(("submission", "2027-01-12"))}, rules, NOW) is None
    assert headline_track({"main": ms(("notification", "2027-03-01")),
                           "demos": ms(("submission", "2027-01-10"))}, rules, NOW) == "main"
    assert headline_track({"tutorials": ms(("submission", "2027-01-10")),
                           "latest track": ms(("submission", "2027-02-10")),
                           "earliest track": ms(("submission", "2027-01-20"))}, rules, NOW) == "earliest track"
    assert headline_track({}, rules, NOW) is None


def obs(track, kind, at, ref="openreview:x", source="openreview", official=True, observed="2026-12-15T10:00:00Z"):
    return {"observed_at": observed, "at": at, "source": source, "ref": ref, "official": official,
            "listing_only": False, "status": "confirmed", "time_assumed": False, "zone_assumed": False,
            "url": None, "previous": [], "raw_type": "submission", "alternatives": []}, (track, kind)


def grouped_of(*entries):
    grouped = {}
    for item, key in entries:
        grouped.setdefault(key, []).append(item)
    return grouped


def test_abstracts_track_of_an_abstract_only_event_moves_to_main(rules):
    """ARGAGE 2027: the official page gives an abstract deadline, OpenReview
    a Conference_Abstracts venue with the same date as a submission."""
    grouped = grouped_of(
        obs("main", "abstract", "2026-12-31T23:59:00-12:00", ref="official:argage", source="official"),
        obs("conference abstracts", "submission", "2026-12-31T22:59:00+00:00"),
        obs("conference abstracts", "notification", "2027-01-31T22:59:00+00:00"),
        obs("conference panels", "submission", "2026-11-18T19:59:00+00:00"))
    result, moved = fold_abstract_tracks(grouped, rules)
    assert {key for key in result} == {("main", "abstract"), ("main", "notification"),
                                      ("conference panels", "submission")}
    assert len(result[("main", "abstract")]) == 2
    assert [(entry["track"], entry["type"], entry["new_type"]) for entry in moved] == [
        ("conference abstracts", "notification", "notification"),
        ("conference abstracts", "submission", "abstract")]


def test_abstracts_track_before_the_paper_deadline_is_the_abstract_deadline(rules):
    grouped = grouped_of(obs("main", "submission", "2027-02-01T23:59:00-12:00"),
                         obs("abstracts", "submission", "2027-01-25T23:59:00-12:00"),
                         obs("abstracts", "notification", "2027-03-25T23:59:00-12:00"))
    result, moved = fold_abstract_tracks(grouped, rules)
    assert result[("main", "abstract")][0]["at"] == "2027-01-25T23:59:00-12:00"
    assert result[("main", "abstract")][0]["raw_type"] == "Abstract submission"
    assert ("abstracts", "notification") in result and ("abstracts", "submission") not in result
    assert moved[0]["reason"] == "abstract_track"


def test_late_abstracts_call_stays_its_own_track(rules):
    """NLDL 2027 and NER 2027: an abstract-only call after the paper deadline."""
    grouped = grouped_of(obs("main", "submission", "2026-08-15T12:00:00+00:00"),
                         obs("abstracts", "submission", "2026-09-24T12:00:00+00:00"))
    result, moved = fold_abstract_tracks(grouped, rules)
    assert result == grouped and moved == []


def test_abstracts_track_on_another_day_than_the_main_abstract_stays(rules):
    grouped = grouped_of(obs("main", "abstract", "2027-01-10T23:59:00-12:00"),
                         obs("main", "submission", "2027-02-01T23:59:00-12:00"),
                         obs("abstracts", "submission", "2027-01-25T23:59:00-12:00"))
    result, moved = fold_abstract_tracks(grouped, rules)
    assert ("abstracts", "submission") in result and moved == []


def mswim(listing_fetched, list_fetched):
    listing = candidate(source="wikicfp", official=False, source_id="188466", title="MSWiM 2025", year=2025,
                        fetched_at=listing_fetched, extra={"partial": True},
                        milestones=[{"label": "Deadline", "at": "Jul 2, 2025", "previous": ["Jun 25, 2025"]}])
    curated = candidate(source="ccfddl", official=False, source_id="mswim25", title="MSWiM 2025", year=2025,
                        fetched_at=list_fetched, timezone="AoE",
                        milestones=[{"type": "submission", "label": "deadline", "at": "2025-07-12 23:59:59"}])
    return listing, curated


@pytest.mark.parametrize("listing_fetched, list_fetched", [
    ("2026-12-15T17:54:17Z", "2026-12-15T17:40:06Z"), ("2026-12-15T17:54:17Z", "2026-12-15T19:23:25Z")])
def test_listing_only_date_loses_to_a_curated_list(listing_fetched, list_fetched):
    """MSWiM 2025: WikiCFP's listing row gives July 2 (extended from June 25),
    ccfddl July 12. ccfddl wins whichever was read last, and the listing's
    date stays only as an outranked reading."""
    listing, curated = mswim(listing_fetched, list_fetched)
    assert listing["listing_only"] and not curated["listing_only"]
    line = history.timeline(history.observations([listing, curated])[("main", "submission")], "submission")
    assert line["current"]["source"] == "ccfddl" and line["current"]["at"].startswith("2025-07-12")
    assert [entry["at"][:10] for entry in line["outranked"]] == ["2025-07-02"]
    assert line["history"] == [] and line["extended_count"] == 0


def test_listing_only_date_is_used_when_alone():
    listing, _ = mswim("2026-12-15T17:54:17Z", None)
    line = history.timeline(history.observations([listing])[("main", "submission")], "submission")
    assert line["current"]["at"].startswith("2025-07-02") and line["outranked"] == []
    assert line["extended_count"] == 1


def test_listing_row_does_not_hide_the_same_sites_event_page():
    page = candidate(source="wikicfp", official=False, source_id="188466", title="MSWiM 2025", year=2025,
                     fetched_at="2026-12-14T10:00:00Z", extra={"partial": False},
                     milestones=[{"label": "Submission Deadline", "at": "Jul 12, 2025"}])
    listing, _ = mswim("2026-12-15T17:54:17Z", None)
    line = history.timeline(history.observations([page, listing])[("main", "submission")], "submission")
    assert line["current"]["ref"] == "wikicfp:188466" and not line["current"]["listing_only"]
    assert line["current"]["at"].startswith("2025-07-12")


def test_official_listing_row_still_loses_to_a_fuller_record():
    easychair = candidate(source="easychair", official=True, source_id="x27", title="X 2027", year=2027,
                          fetched_at="2026-12-15T18:00:00Z", extra={"partial": True},
                          milestones=[{"type": "submission", "label": "Submission deadline", "at": "2027-01-10"}])
    curated = candidate(source="ccfddl", official=False, source_id="x27", title="X 2027", year=2027,
                        fetched_at="2026-12-15T17:00:00Z",
                        milestones=[{"type": "submission", "label": "deadline", "at": "2027-01-20"}])
    line = history.timeline(history.observations([easychair, curated])[("main", "submission")], "submission")
    assert line["current"]["source"] == "ccfddl"


def test_stored_changes_through_an_outranked_date_are_dropped():
    stored = [
        {"kind": "source_change", "old": "2025-07-02T23:59:00-12:00", "new": "2025-07-12T23:59:59-12:00",
         "detected_at": "2026-12-15T17:40:06Z", "source": "ccfddl"},
        {"kind": "source_change", "old": "2025-07-12T23:59:59-12:00", "new": "2025-07-02T23:59:00-12:00",
         "detected_at": "2026-12-15T17:54:17Z", "source": "wikicfp"},
        {"kind": "extended", "old": "2025-06-25T23:59:00-12:00", "new": "2025-07-02T23:59:00-12:00",
         "detected_at": "2026-12-15T17:54:17Z", "source": "wikicfp", "reported_by_source": True},
        {"kind": "extended", "old": "2025-07-01T23:59:59-12:00", "new": "2025-07-12T23:59:59-12:00",
         "detected_at": "2026-12-10T00:00:00Z", "source": "ccfddl"},
    ]
    assert history.drop_outranked(stored, ["2025-07-02T23:59:00-12:00"]) == stored[3:]
    assert history.drop_outranked(stored, []) == stored


def write_raw(data, source, records):
    folder = data / "raw" / source
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "2026-12-15.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records),
                                             encoding="utf-8")


def raw(source, source_id, title, year, milestones, fetched_at="2026-12-15T17:40:00Z", **fields):
    record = {"schema": "cfp.raw/1", "source": source, "source_id": source_id, "fetched_at": fetched_at,
              "title": title, "acronym": title.split()[0], "year": year, "milestones": milestones}
    record.update(fields)
    return record


@pytest.fixture()
def small_run(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    (data / "overrides").mkdir()
    write_raw(data, "ccfddl", [
        raw("ccfddl", "mswim25", "MSWiM 2025", 2025, [
            {"type": "submission", "label": "deadline", "at": "2025-07-12 23:59:59", "timezone": "AoE"}]),
        raw("ccfddl", "ches27", "CHES 2027", 2027, [
            {"type": "submission", "label": "deadline", "track": f"cycle {number}", "at": day, "timezone": "AoE"}
            for number, day in enumerate(["2026-07-15", "2026-10-15", "2027-01-15", "2027-04-15"], start=1)]),
    ])
    write_raw(data, "wikicfp", [
        raw("wikicfp", "188466", "MSWiM 2025", 2025, [
            {"label": "Deadline", "at": "Jul 2, 2025", "previous": ["Jun 25, 2025"]}],
            fetched_at="2026-12-15T17:54:17Z", extra={"partial": True}),
    ])
    write_raw(data, "aideadlines", [
        raw("aideadlines", "ches27tut", "CHES 2027", 2027, [
            {"type": "submission", "label": "Tutorial proposals", "track": "tutorials", "at": "2026-12-20"}]),
    ])
    return build.run(tmp_path, generated_at="2026-12-15T00:00:00Z", write=False)


def test_build_shows_the_curated_date_and_the_next_round(small_run):
    index = {edition["id"]: edition for edition in small_run["index"]["editions"]}
    mswim_sub = [m for m in index["mswim-2025"]["milestones"] if m["type"] == "submission"]
    assert [m["at"][:10] for m in mswim_sub] == ["2025-07-12"]
    outranked = small_run["editions"]["mswim-2025"]["provenance"]["milestones_outranked"]
    assert [(entry["at"][:10], entry["reason"], entry["ref"]) for entry in outranked] == [
        ("2025-07-02", "listing_only", "wikicfp:188466")]
    ches = index["ches-2027"]["milestones"]
    assert {(m["track"], m["type"], m["at"][:10]) for m in ches} == {("cycle 3", "submission", "2027-01-15")}
    tracks = [track["id"] for track in small_run["editions"]["ches-2027"]["tracks"]]
    assert tracks == ["cycle 1", "cycle 2", "cycle 3", "cycle 4", "tutorials"]
