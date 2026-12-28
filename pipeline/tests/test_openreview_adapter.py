"""Tests of the OpenReview adapter on answers saved from the real API."""

import copy
import io
import json
import urllib.error
from datetime import date, datetime, timedelta, timezone
from email.message import Message
from pathlib import Path

import jsonschema

from pipeline.adapters import openreview
from pipeline.adapters.http import PoliteClient
from pipeline.tests.conftest import FIXTURES, REPO, candidate

HERE = FIXTURES / "openreview"
TODAY = date(2026, 12, 15)
SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def group(name):
    return load(name)["groups"][0]


def iclr_invitation():
    return load("invitation_iclr_2027_expired.json")["invitations"][0]


def as_candidate(record):
    fields = dict(record)
    fields.pop("source")
    return candidate(source="openreview", **fields)


class FakeAnswer:
    """Minimal stand-in for an ``urlopen`` answer."""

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


def make_opener(pages, seen):
    """Opener answering from ``{url: (status, body)}``; other URLs give 404."""

    def opener(request, timeout):
        seen.append(request.full_url)
        status, body = pages.get(request.full_url, (404, ""))
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "x", Message(), io.BytesIO(b""))
        return FakeAnswer(body, status)

    return opener


def group_url(venue):
    return f"{openreview.API}/groups?id={venue}"


def api_pages():
    """Fake API with the saved answers."""
    pages = {
        f"{openreview.API}/robots.txt": (200, "User-agent: *\nDisallow: /*?*email=\n"),
        openreview.ACTIVE_URL: (200, (HERE / "active_venues.json").read_text(encoding="utf-8")),
        openreview.OPEN_URL: (400, ""),
        group_url("ICLR.cc/2027/Conference"): (200, (HERE / "group_iclr_2027.json").read_text(encoding="utf-8")),
        group_url("ICML.cc/2027/Conference"): (200, (HERE / "group_icml_2027.json").read_text(encoding="utf-8")),
        group_url("NeurIPS.cc/2026/Conference"): (200, (HERE / "group_neurips_2026.json").read_text(encoding="utf-8")),
        openreview.invitation_url("ICLR.cc/2027/Conference/-/Submission"):
            (200, (HERE / "invitation_iclr_2027_expired.json").read_text(encoding="utf-8")),
    }
    return pages


def test_filter_keeps_events_and_drops_the_rest():
    expected = {
        "ICLR.cc/2027/Conference": None,
        "ACM.org/CHI/2026/Workshop/Human-Agent_Collaboration": None,
        "NeurIPS.cc/2026/Position_Paper_Track": None,
        "MMSYM.org/2025/Symposium": None,
        "TMLR": "no year",
        "JMLR": "no year",
        "HKUST.edu/2024/AIAA5027": "old",
        "jpmorganchase.com/AIR/2024/Newsletter/Round_1": "old",
        "TbiLLC/2026/Postproceedings": "non-event",
        "thecvf.com/CVPR/2027/Workshop_Proposals": "non-event",
        "aclweb.org/ACL/2027/Workshop/FinNLP_ARR_Commitment": "non-event",
        "NASSLLI/2027/Summer_School": "non-event",
        "aclweb.org/ACL/ARR/2027/January": "review cycle",
        "hanyang.ac.kr/HYU/2026/CSE4057": "course",
        "tsinghua.edu.cn/THU/2026/Fall/CoDL": "course",
    }
    for venue, reason in expected.items():
        assert openreview.skip_reason(venue, 2026) == reason, venue


def test_venue_id_structure():
    workshop = openreview.parse_venue_id("ACM.org/CHI/2026/Workshop/Human-Agent_Collaboration")
    assert (workshop["acronym"], workshop["year"], workshop["kind"], workshop["parent"]) == (
        "Human-Agent Collaboration", 2026, "workshop", "CHI 2026")
    iclr_workshop = openreview.parse_venue_id("ICLR.cc/2027/Workshop/AIWILD")
    assert (iclr_workshop["acronym"], iclr_workshop["parent"]) == ("AIWILD", "ICLR 2027")
    conference = openreview.parse_venue_id("ICLR.cc/2027/Conference")
    assert (conference["acronym"], conference["kind"], conference["track"]) == ("ICLR", "conference", "main")
    track = openreview.parse_venue_id("NeurIPS.cc/2026/Position_Paper_Track")
    assert (track["acronym"], track["track"]) == ("NeurIPS", "Position Paper Track")
    symposium = openreview.parse_venue_id("AIAL/Symposium/2026")
    assert (symposium["acronym"], symposium["kind"]) == ("AIAL", "symposium")
    own = openreview.parse_venue_id("umass.edu/University_of_Massachusetts/2027/FASAL")
    assert (own["acronym"], own["track"]) == ("FASAL", "main")


def test_subtitle_and_date_text():
    assert openreview.parse_subtitle("ICLR 2027") == ("ICLR", 2027)
    assert openreview.parse_subtitle("NeurIPS 2026") == ("NeurIPS", 2026)
    assert openreview.parse_subtitle("The Second Workshop on Long Names 2026")[0] is None
    deadlines, when = openreview.parse_date_text(
        "Submission Start: Apr 15 2026 12:00PM UTC-0, Abstract Registration: May 05 2026 11:59AM UTC-0, "
        "Submission Deadline: May 07 2026 11:59AM UTC-0")
    assert deadlines == [("Abstract Registration", "May 05 2026 11:59AM UTC-0"),
                         ("Submission Deadline", "May 07 2026 11:59AM UTC-0")]
    assert when is None
    assert openreview.parse_date_text("April 23-27, 2027") == ([], "April 23-27, 2027")
    assert openreview.parse_date_text("") == ([], None)


def test_epoch_times_are_utc():
    assert openreview.epoch_iso(1789819140000) == "2026-09-19T11:59:00Z"
    assert openreview.epoch_date(1808769600000) == "2027-04-26"
    assert openreview.epoch_iso(None) is None


def test_iclr_record_from_closed_invitation():
    record = openreview.build_record("ICLR.cc/2027/Conference", group("group_iclr_2027.json"),
                                     iclr_invitation(), None, "2026-12-15T01:53:00Z")
    jsonschema.validate(record, SCHEMA)
    assert record["source_url"] == "https://openreview.net/group?id=ICLR.cc/2027/Conference"
    assert (record["title"], record["acronym"], record["year"], record["kind"]) == ("ICLR 2027", "ICLR", 2027, "conference")
    assert record["name"] == "The Fifteenth International Conference on Learning Representations"
    assert record["location"] == "San Francisco, CA, USA"
    assert record["homepage"] == "https://iclr.cc/Conferences/2027"
    assert record["start"] == "2027-04-26" and record["when"] is None
    assert [(m["type"], m["label"], m["at"], m["timezone"]) for m in record["milestones"]] == [
        ("submission", "Submission deadline (OpenReview)", "2026-09-19T11:59:00Z", "UTC")]
    assert record["extra"]["expdate"] == "2026-09-19T12:29:00Z"
    assert record["extra"]["cdate"] == "2026-08-19T11:59:00Z"
    assert record["original"]["invitation"]["duedate"] == 1789819140000
    assert "@" not in json.dumps(record)
    built = as_candidate(record)
    assert (built["acronym"], built["year"], built["start"]) == ("ICLR", 2027, "2027-04-26")
    assert [(m["type"], m["at"], m["status"], m["zone_assumed"]) for m in built["milestones"]] == [
        ("submission", "2026-09-19T11:59:00+00:00", "confirmed", False)]


def test_full_submission_invitation_turns_the_first_deadline_into_the_abstract():
    full = dict(iclr_invitation(), id="ICLR.cc/2027/Conference/-/Full_Submission",
                duedate=1790423940000, expdate=1790425740000)
    record = openreview.build_record("ICLR.cc/2027/Conference", group("group_iclr_2027.json"),
                                     iclr_invitation(), full, "2026-12-15T01:53:00Z")
    jsonschema.validate(record, SCHEMA)
    built = as_candidate(record)
    assert sorted((m["type"], m["at"]) for m in built["milestones"]) == [
        ("abstract", "2026-09-19T11:59:00+00:00"), ("submission", "2026-09-26T11:59:00+00:00")]


def test_neurips_deadlines_from_date_text_and_text_start():
    record = openreview.build_record("NeurIPS.cc/2026/Conference", group("group_neurips_2026.json"),
                                     None, None, "2026-12-15T01:53:00Z")
    jsonschema.validate(record, SCHEMA)
    assert record["start"] == "Dec 06 2026" and record["when"] is None
    assert record["extra"]["invitation_id"] is None
    built = as_candidate(record)
    assert (built["acronym"], built["year"], built["start"]) == ("NeurIPS", 2026, "2026-12-06")
    assert [(m["type"], m["at"]) for m in built["milestones"]] == [
        ("abstract", "2026-05-05T11:59:00+00:00"), ("submission", "2026-05-07T11:59:00+00:00")]


def test_invitation_deadline_wins_over_the_same_type_in_date_text():
    neurips = group("group_neurips_2026.json")
    invitation = {"id": "NeurIPS.cc/2026/Conference/-/Submission", "duedate": 1778241540000}
    record = openreview.build_record("NeurIPS.cc/2026/Conference", neurips, invitation, None, "2026-12-15T01:53:00Z")
    types = [(m["type"], m["label"]) for m in record["milestones"]]
    assert types == [("submission", "Submission deadline (OpenReview)"), (None, "Abstract Registration")]


def test_workshop_record_and_track_record():
    workshop_group = {"id": "ACM.org/CHI/2026/Workshop/Human-Agent_Collaboration", "content": {
        "title": {"value": "Workshop on Human-Agent Collaboration"},
        "subtitle": {"value": "CHI 2026 Workshop HAC"},
        "contact": {"value": "organisers@example.org"},
        "location": {"value": "Contact organisers@example.org"},
    }}
    record = openreview.build_record(workshop_group["id"], workshop_group, None, None, "2026-12-15T01:53:00Z")
    jsonschema.validate(record, SCHEMA)
    assert (record["kind"], record["parent"], record["acronym"]) == ("workshop", "CHI 2026", "Human-Agent Collaboration")
    assert "@" not in json.dumps(record)
    built = as_candidate(record)
    assert built["year"] == 2026 and built["acronym_norm"] == "HUMANAGENTCOLLABORATION"

    track_group = {"id": "NeurIPS.cc/2026/Position_Paper_Track", "content": {
        "title": {"value": "NeurIPS 2026 Position Paper Track"}, "subtitle": {"value": "NeurIPS 2026"}}}
    invitation = {"id": "NeurIPS.cc/2026/Position_Paper_Track/-/Submission", "duedate": 1778241540000}
    record = openreview.build_record(track_group["id"], track_group, invitation, None, "2026-12-15T01:53:00Z")
    built = as_candidate(record)
    assert (built["acronym"], built["year"]) == ("NeurIPS", 2026)
    assert [(m["track"], m["type"]) for m in built["milestones"]] == [("position paper track", "submission")]


def test_order_puts_open_and_next_year_first():
    venues = ["NeurIPS.cc/2026/Conference", "ICLR.cc/2027/Conference", "MMSYM.org/2025/Symposium",
              "colmweb.org/COLM/2026/Conference"]
    ordered = openreview.order_venues(venues, TODAY, {"colmweb.org/COLM/2026/Conference"}, 200, {})
    assert ordered[0] == "colmweb.org/COLM/2026/Conference"
    assert ordered[1] == "ICLR.cc/2027/Conference"
    assert ordered[-1] == "MMSYM.org/2025/Symposium"


def test_ranked_series_come_before_open_workshops():
    ranked = {"neurips": "A*", "iclr": "A*", "uai": "A", "www": "A*"}
    venues = ["AAAI.org/2027/Workshop/MusIML", "UAI.org/2027/Conference", "NeurIPS.cc/2026/Conference",
              "ICLR.cc/2027/Conference", "NeurIPS.cc/2026/Workshop/FMs", "ACM.org/TheWebConf/2027/Conference",
              "NeurIPS.cc/2026/Position_Paper_Track", "MMSYM.org/2025/Symposium"]
    open_now = {"AAAI.org/2027/Workshop/MusIML", "NeurIPS.cc/2026/Workshop/FMs"}
    ordered = openreview.order_venues(venues, TODAY, open_now, 200, ranked)
    assert ordered[:5] == ["ACM.org/TheWebConf/2027/Conference", "ICLR.cc/2027/Conference",
                           "NeurIPS.cc/2026/Conference", "NeurIPS.cc/2026/Position_Paper_Track",
                           "UAI.org/2027/Conference"]
    assert set(ordered[5:7]) == {"AAAI.org/2027/Workshop/MusIML", "NeurIPS.cc/2026/Workshop/FMs"}
    assert ordered[-1] == "MMSYM.org/2025/Symposium"


def test_load_ranked_reads_the_tables():
    ranked = openreview.load_ranked()
    assert ranked["neurips"] == "A*"
    assert ranked["iclr"] == "A*"
    assert openreview.venue_rank("NeurIPS.cc/2026/Conference", ranked) == "A*"
    assert openreview.venue_rank("NeurIPS.cc/2026/Workshop/FMs", ranked) is None


def test_fetch_on_fake_api(tmp_path):
    seen = []
    client = PoliteClient(cache_dir=tmp_path, min_delay=0, sleep=lambda s: None,
                          opener=make_opener(api_pages(), seen))
    records, log = openreview.fetch(client, today=TODAY, fetched_at="2026-12-15T01:53:00Z")
    assert log["reachable"] and log["active_status"] == 200 and log["open_status"] == 400
    assert log["skipped"] == {"no year": 2, "old": 2, "non-event": 4, "review cycle": 1, "course": 1}
    by_id = {record["source_id"]: record for record in records}
    # Groups that answered 404 give no record; ICML exists but has no invitation yet.
    assert set(by_id) == {"ICLR.cc/2027/Conference", "ICML.cc/2027/Conference", "NeurIPS.cc/2026/Conference"}
    assert by_id["ICML.cc/2027/Conference"]["milestones"] == []
    assert by_id["ICML.cc/2027/Conference"]["location"] == "Rio de Janeiro, Brazil"
    assert by_id["ICLR.cc/2027/Conference"]["milestones"][0]["at"] == "2026-09-19T11:59:00Z"
    for record in records:
        jsonschema.validate(record, SCHEMA)
        assert "@" not in json.dumps(record)
    assert not any("email=" in url for url in seen)
    # A second run the same day is served from the cache, except answers
    # that are never cached (404).
    again = []
    client = PoliteClient(cache_dir=tmp_path, min_delay=0, sleep=lambda s: None,
                          opener=make_opener(api_pages(), again))
    records_again, _ = openreview.fetch(client, today=TODAY, fetched_at="2026-12-15T01:53:00Z")
    assert len(records_again) == len(records)
    assert openreview.ACTIVE_URL not in again
    assert group_url("ICLR.cc/2027/Conference") not in again


def test_request_cap_and_rate_limit_stop_the_run(tmp_path):
    seen = []
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda s: None,
                          opener=make_opener(api_pages(), seen))
    records, log = openreview.fetch(client, today=TODAY, cap=5)
    assert log["requests"] <= 5 and log["stopped"] == "request cap"
    pages = api_pages()
    pages[group_url("ICLR.cc/2027/Conference")] = (429, "")
    seen = []
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda s: None, opener=make_opener(pages, seen))
    records, log = openreview.fetch(client, today=TODAY, use_open=False)
    assert log["stopped"] == "HTTP 429"
    assert seen.count(group_url("ICLR.cc/2027/Conference")) == 1
    assert len(seen) == 3  # robots.txt, active_venues, the refused group


def test_unreachable_api_is_reported(tmp_path):
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda s: None, opener=make_opener({}, []))
    records, log = openreview.fetch(client, today=TODAY)
    assert records == [] and not log["reachable"]
    assert log["active_status"] == 404


def test_closed_invitations_stay_cached_longer(tmp_path):
    url = openreview.invitation_url("ICLR.cc/2027/Conference/-/Submission")
    pages = api_pages()
    seen = []
    client = PoliteClient(cache_dir=tmp_path, min_delay=0, sleep=lambda s: None, opener=make_opener(pages, seen))
    now = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)
    invitation, _ = openreview.get_invitation(openreview.Budget(client, 10), "ICLR.cc/2027/Conference/-/Submission", now)
    assert invitation["duedate"] == 1789819140000
    # Age the cached copy by two days: a long-closed invitation is not asked again.
    meta_path = next(path for path in Path(tmp_path).glob("*.json")
                     if json.loads(path.read_text(encoding="utf-8"))["url"] == url)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["saved_at"] = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    count = len(seen)
    openreview.get_invitation(openreview.Budget(client, 10), "ICLR.cc/2027/Conference/-/Submission", now)
    assert len(seen) == count
    # Right after the deadline the same copy is refreshed.
    soon = datetime(2026, 9, 21, 12, tzinfo=timezone.utc)
    openreview.get_invitation(openreview.Budget(client, 10), "ICLR.cc/2027/Conference/-/Submission", soon)
    assert seen[-1] == url


def test_open_invitations_give_venues():
    invitation = {"id": "auai.org/UAI/2027/Conference/-/Submission", "domain": "auai.org/UAI/2027/Conference"}
    assert openreview.venue_from_invitation(invitation) == "auai.org/UAI/2027/Conference"
    assert openreview.venue_from_invitation({"id": "auai.org/UAI/2027/Conference/-/Withdrawn_Submission"}) is None
    assert openreview.venue_from_invitation({"id": "auai.org/UAI/2027/Conference/Reviewers/-/Bid"}) is None
    error = load("open_invitations_error.json")
    assert error["status"] == 400


def test_start_date_before_the_deadline_is_not_the_event_start():
    # OpenReview's start_date of many venues is the day submissions opened.
    venue = copy.deepcopy(group("group_iclr_2027.json"))
    venue["content"]["start_date"] = {"value": 1791867600000}  # 2026-10-13, deadline 2026-09-19 is earlier
    record = openreview.build_record("ICLR.cc/2027/Conference", venue, iclr_invitation(), None, "2026-12-15T01:53:00Z")
    assert record["start"] == "2026-10-13"
    venue["content"]["start_date"] = {"value": 1787000000000}  # 2026-08-17, before the 2026-09-19 deadline
    record = openreview.build_record("ICLR.cc/2027/Conference", venue, iclr_invitation(), None, "2026-12-15T01:53:00Z")
    jsonschema.validate(record, SCHEMA)
    assert record["start"] is None
    assert record["extra"]["start_date_before_deadline"] == "2026-08-17"


def test_year_follows_the_event_dates():
    assert openreview.dated_year("2027-03-10", None, [], 2026) == 2027
    assert openreview.dated_year(None, "March 10-12, 2027", [], 2026) == 2027
    assert openreview.dated_year(None, None, ["2026-10-01", "2027-01-15"], 2026) == 2027
    # A deadline in the year before the event says nothing.
    assert openreview.dated_year(None, None, ["2026-10-01"], 2027) is None
    assert openreview.dated_year(None, None, [], 2026) is None
    assert openreview.dated_year("2026-12-14", None, [], 2027) == 2027


def track_record(venue_id, name, at):
    return openreview.raw_record(
        "openreview", venue_id, "2026-12-15T00:00:00Z", acronym=venue_id.rsplit("/", 1)[-1], year=2027, name=name,
        milestones=[openreview.milestone("submission", "Submission deadline (OpenReview)", at)],
        venue_id=venue_id)


CVPATH = "thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro"


def test_track_venue_joins_its_workshop():
    """A short-papers venue named after its workshop is a track of it, not another event."""
    main = track_record(CVPATH, "Vision for Biomedical Discovery (CVPath+Vision4Neuro)", "2026-10-17T11:59:00Z")
    short = track_record(CVPATH + "-Short-Papers-And-Abstracts",
                         "Vision for Biomedical Discovery (CVPath+Vision4Neuro) - Short Papers and Extended Abstracts",
                         "2026-11-14T11:59:00Z")
    records = openreview.fold_tracks([main, short], [CVPATH, CVPATH + "-Short-Papers-And-Abstracts"])
    assert records == [main]
    assert [(m["track"], m["at"]) for m in main["milestones"]] == [
        ("main", "2026-10-17T11:59:00Z"), ("short papers and abstracts", "2026-11-14T11:59:00Z")]


def test_track_venue_without_its_workshop_record():
    """When only the track was read, it keeps the workshop's acronym and the track name."""
    short = track_record(CVPATH + "-Short-Papers-And-Abstracts",
                         "Vision for Biomedical Discovery (CVPath+Vision4Neuro) - Short Papers and Extended Abstracts",
                         "2026-11-14T11:59:00Z")
    (record,) = openreview.fold_tracks([short], [CVPATH, CVPATH + "-Short-Papers-And-Abstracts"])
    assert record["acronym"] == "CVPath-Vision4Neuro"
    assert record["name"] == "Vision for Biomedical Discovery (CVPath+Vision4Neuro)"
    assert record["milestones"][0]["track"] == "short papers and abstracts"
    assert record["extra"]["track_of"] == CVPATH


def test_main_track_venue_is_not_folded():
    """Conference_Regular_Track is the main track itself; other ids are left alone."""
    venues = ["IEEE.org/ICHI/2027/Conference", "IEEE.org/ICHI/2027/Conference_Regular_Track",
              "ICLR.cc/2027/Conference", "ICLR.cc/2026/Conference-Extra"]
    assert openreview.track_parent("IEEE.org/ICHI/2027/Conference_Regular_Track", venues) is None
    assert openreview.track_parent("ICLR.cc/2027/Conference", venues) is None
    assert openreview.track_parent("NeurIPS.cc/2026/Workshop/PhysWorldAI_Poster",
                                   ["NeurIPS.cc/2026/Workshop/PhysWorldAI"]) == (
        "NeurIPS.cc/2026/Workshop/PhysWorldAI", "poster")


def test_cache_ttl_outlasts_weekly_sync():
    assert openreview.GROUP_MAX_AGE >= timedelta(days=14)
    assert openreview.CLOSED_MAX_AGE >= timedelta(days=14)


def test_fetch_carries_forward_failed_or_unreached_active_venues(tmp_path):
    from pipeline.adapters.http import raw_record, write_jsonl

    out_path = tmp_path / "openreview" / "2026-12-28.jsonl"
    prev_path = tmp_path / "openreview" / "2026-12-21.jsonl"
    prev_icml = raw_record("openreview", "ICML.cc/2027/Conference", "2026-12-21T00:00:00Z", name="Prev ICML")
    prev_retired = raw_record("openreview", "OLD.cc/2025/Conference", "2026-12-21T00:00:00Z", name="Retired")
    write_jsonl([prev_icml, prev_retired], prev_path)

    pages = api_pages()
    pages[group_url("ICML.cc/2027/Conference")] = (500, "")
    seen = []
    client = PoliteClient(cache_dir=None, min_delay=0, retries=0, sleep=lambda _: None,
                          opener=make_opener(pages, seen))
    records, log = openreview.fetch(client, today=TODAY, cap=20, use_open=False, ranked={}, out_path=out_path)
    by_id = {record["source_id"]: record for record in records}
    assert "ICLR.cc/2027/Conference" in by_id
    assert "ICML.cc/2027/Conference" in by_id
    assert by_id["ICML.cc/2027/Conference"]["name"] == "Prev ICML"
    assert by_id["ICML.cc/2027/Conference"]["fetched_at"] == "2026-12-21T00:00:00Z"
    assert "OLD.cc/2025/Conference" not in by_id
    assert log["carried_forward"] == 1


def test_fetch_does_not_carry_forward_when_zero_fresh_records(tmp_path):
    from pipeline.adapters.http import raw_record, write_jsonl

    out_path = tmp_path / "openreview" / "2026-12-28.jsonl"
    prev_path = tmp_path / "openreview" / "2026-12-21.jsonl"
    write_jsonl([raw_record("openreview", "ICML.cc/2027/Conference", "2026-12-21T00:00:00Z")], prev_path)

    pages = {
        f"{openreview.API}/robots.txt": (200, "User-agent: *\nAllow: /\n"),
        openreview.ACTIVE_URL: (503, ""),
        openreview.OPEN_URL: (503, ""),
    }
    client = PoliteClient(cache_dir=None, min_delay=0, retries=0, sleep=lambda _: None,
                          opener=make_opener(pages, []))
    records, log = openreview.fetch(client, today=TODAY, cap=10, use_open=True, ranked={}, out_path=out_path)
    assert records == []
    assert not log["reachable"]

