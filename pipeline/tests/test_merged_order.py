"""Tests of the order repair of a track merged from several sources."""

import json
from datetime import date

from pipeline.normalize import build
from pipeline.normalize.order import settle


def obs(source, at, observed_at="2026-12-15T00:00:00Z", official=None, listing_only=False):
    """One observation as :func:`pipeline.normalize.history.observations` gives it."""
    if official is None:
        official = source in ("official", "edas")
    return {"source": source, "at": at, "observed_at": observed_at, "official": official,
            "listing_only": listing_only, "alternatives": [], "ref": f"{source}:1", "previous": []}


def pick(*items, extended=False):
    """A pick whose chosen observation is the last of ``items``."""
    return {"current": items[-1], "items": list(items), "extended": extended}


WIKI = "2026-12-15T20:41:45Z"
OFFICIAL = "2026-12-15T20:07:20Z"


def test_track_in_order_is_left_alone():
    picks = {"submission": pick(obs("official", "2026-11-24")),
             "notification": pick(obs("wikicfp", "2026-12-13", WIKI)),
             "camera_ready": pick(obs("wikicfp", "2026-12-13", WIKI))}
    assert settle(picks, date(2027, 1, 25), date(2027, 1, 27)) == {}


def test_extended_submission_drops_stale_notification():
    # WONS 2027: the official page moved the paper deadline to Nov 24;
    # WikiCFP still shows the notification of Nov 13.
    picks = {"abstract": pick(obs("wikicfp", "2026-10-02", WIKI)),
             "submission": pick(obs("wikicfp", "2026-10-09", WIKI), obs("official", "2026-11-24", OFFICIAL),
                                extended=True),
             "notification": pick(obs("wikicfp", "2026-11-13", WIKI)),
             "camera_ready": pick(obs("wikicfp", "2026-12-11", WIKI), obs("official", "2026-12-14", OFFICIAL))}
    changes = settle(picks, date(2027, 1, 25), date(2027, 1, 27))
    assert set(changes) == {"notification"}
    assert changes["notification"]["action"] == "dropped" and changes["notification"]["old"]["at"] == "2026-11-13"


def test_official_dates_drop_older_camera_ready():
    # IMISS 2027: official submission Dec 23 and notification Jan 6;
    # WikiCFP camera-ready Dec 20 is from the earlier schedule.
    picks = {"abstract": pick(obs("wikicfp", "2026-11-20", WIKI)),
             "submission": pick(obs("wikicfp", "2026-11-23", WIKI), obs("official", "2026-12-23", OFFICIAL)),
             "notification": pick(obs("wikicfp", "2026-12-13", WIKI), obs("official", "2027-01-06", OFFICIAL)),
             "camera_ready": pick(obs("wikicfp", "2026-12-20", WIKI)),
             "registration": pick(obs("official", "2027-01-12", OFFICIAL))}
    changes = settle(picks, date(2027, 2, 20), date(2027, 2, 22))
    assert set(changes) == {"camera_ready"} and changes["camera_ready"]["action"] == "dropped"


def test_extended_cycle_drops_curated_notification():
    # BlockSys 2027 cycle 1: the official page extended the paper deadline
    # to Jan 31; ccfddl keeps the notification of Dec 31.
    picks = {"submission": pick(obs("ccfddl", "2026-11-30T23:59:59-12:00", "2026-12-15T19:23:25Z"),
                                obs("official", "2027-01-31", OFFICIAL), extended=True),
             "notification": pick(obs("ccfddl", "2026-12-31T23:59:59-12:00", "2026-12-15T19:23:25Z"))}
    changes = settle(picks, None, None)
    assert set(changes) == {"notification"} and changes["notification"]["action"] == "dropped"


def test_official_abstract_drops_older_edas_registration():
    # EAAOP8 2027: EDAS "papers can be registered until Dec 15" read as the
    # paper deadline; the newer official page gives the abstract on Jan 8.
    picks = {"abstract": pick(obs("official", "2027-01-08", OFFICIAL)),
             "submission": pick(obs("edas", "2026-12-15", "2026-12-15T00:00:00Z")),
             "registration": pick(obs("official", "2026-11-22", OFFICIAL))}
    changes = settle(picks, None, None)
    assert set(changes) == {"submission"} and changes["submission"]["action"] == "dropped"


def test_trusted_source_gives_its_own_value():
    # The official page shows the extended paper deadline and its own
    # notification; a newer curated list re-read the old notification.
    picks = {"submission": pick(obs("official", "2027-01-31", OFFICIAL), extended=True),
             "notification": pick(obs("official", "2027-03-01", OFFICIAL),
                                  obs("ccfddl", "2026-12-31", "2026-12-16T00:00:00Z", official=True))}
    changes = settle(picks, None, None)
    assert changes["notification"]["action"] == "replaced"
    assert changes["notification"]["new"]["at"] == "2027-03-01"


def test_date_after_the_event_start_is_not_the_anchor():
    # CI2A 2027: the official page's "submission" on Mar 21 falls after the
    # event start (Mar 19); WikiCFP's own schedule fits and is kept.
    picks = {"submission": pick(obs("wikicfp", "2026-12-15", WIKI), obs("official", "2027-03-21", OFFICIAL)),
             "notification": pick(obs("wikicfp", "2027-01-15", WIKI)),
             "camera_ready": pick(obs("wikicfp", "2027-02-01", WIKI))}
    changes = settle(picks, date(2027, 3, 19), date(2027, 3, 21))
    assert set(changes) == {"submission"} and changes["submission"]["action"] == "replaced"
    assert changes["submission"]["new"]["at"] == "2026-12-15"


def test_equal_days_are_in_order():
    picks = {"submission": pick(obs("official", "2026-12-01T23:59:00-12:00", OFFICIAL)),
             "notification": pick(obs("wikicfp", "2026-12-01", WIKI))}
    assert settle(picks, None, None) == {}


def test_build_drops_stale_notification(fixture_root):
    """A full run records the drop and keeps the other tracks and dates."""
    wiki = {"schema": "cfp.raw/1", "source": "wikicfp", "source_id": "977001", "fetched_at": WIKI,
            "acronym": "ORDX", "year": 2027, "name": "Order Example Conference on Networks",
            "homepage": "https://2027.ordx.example.org/", "start": "2027-01-25", "end": "2027-01-27",
            "location": "Hanoi, Vietnam",
            "milestones": [{"label": "Abstract Registration Due", "type": "abstract", "at": "Oct 2, 2026"},
                           {"label": "Submission Deadline", "type": "submission", "at": "Oct 9, 2026"},
                           {"label": "Notification Due", "type": "notification", "at": "Nov 13, 2026"},
                           {"label": "Final Version Due", "type": "camera_ready", "at": "Dec 11, 2026"}]}
    official = {"schema": "cfp.raw/1", "source": "official", "source_id": "ordx-2027", "fetched_at": OFFICIAL,
                "acronym": "ORDX", "year": 2027, "name": "Order Example Conference on Networks",
                "homepage": "https://2027.ordx.example.org/",
                "milestones": [{"label": "Paper submission", "type": "submission", "at": "November 24, 2026",
                                "previous": ["October 9, 2026"]},
                               {"label": "Final manuscript", "type": "camera_ready", "at": "December 14, 2026",
                                "previous": ["December 11, 2026"]}]}
    for source, record in (("wikicfp", wiki), ("official", official)):
        folder = fixture_root / "data" / "raw" / source
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "2026-12-15.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
    result = build.run(fixture_root, generated_at="2026-12-15T21:00:00Z")
    detail = next(value for key, value in result["editions"].items() if key.startswith("ordx-2027"))
    [track] = detail["tracks"]
    kinds = {milestone["type"]: milestone["at"][:10] for milestone in track["milestones"]}
    assert kinds == {"abstract": "2026-10-02", "submission": "2026-11-24", "camera_ready": "2026-12-14"}
    [entry] = [entry for entry in detail["provenance"]["milestones_dropped"] if entry["reason"] == "order"]
    assert entry["type"] == "notification" and entry["at"].startswith("2026-11-13")
    assert entry["sources"] == ["wikicfp"] and "replaced_by" not in entry
    assert not [item for item in result["queue"]["items"]
                if item["kind"] == "milestone_dropped" and item.get("edition_id") == detail["id"]]
