"""Tests of the community deadline list adapter on files copied from the real lists."""

import io
import json
import tarfile
import urllib.error
from datetime import date
from email.message import Message
from pathlib import Path

import jsonschema
import pytest
import yaml

from pipeline.adapters import deadline_lists
from pipeline.adapters.http import PoliteClient
from pipeline.tests.conftest import FIXTURES, REPO, candidate

FETCHED = "2026-12-15T02:29:00Z"
SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))
CONFIG = deadline_lists.load_config()


def tarball(root, top, commit="0123abcd", extra=None):
    """A GitHub-like ``.tar.gz`` of the fixture folder, built in memory."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz", format=tarfile.PAX_FORMAT,
                      pax_headers={"comment": commit}) as archive:
        for path in sorted(Path(root).rglob("*.yml")):
            data = path.read_bytes()
            info = tarfile.TarInfo(f"{top}/{path.relative_to(root).as_posix()}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        for name, data in (extra or {}).items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def ccfddl_records(min_year=2025):
    payload = tarball(FIXTURES / "ccfddl", "ccf-deadlines-main")
    records, skipped, commit = deadline_lists.convert("ccfddl", payload, FETCHED, CONFIG["ccfddl"], min_year)
    assert skipped == 0 and commit == "0123abcd"
    return {record["source_id"]: record for record in records}


def aideadlines_records(min_year=2025):
    payload = tarball(FIXTURES / "aideadlines", "ai-deadlines-main")
    records, skipped, _ = deadline_lists.convert("aideadlines", payload, FETCHED, CONFIG["aideadlines"], min_year)
    assert skipped == 0
    return {record["source_id"]: record for record in records}


def secdeadlines_records(min_year=2025):
    content = (FIXTURES / "secdeadlines" / "conferences.yml").read_text(encoding="utf-8")
    records, skipped, _ = deadline_lists.convert("secdeadlines", content, FETCHED, CONFIG["secdeadlines"], min_year)
    assert skipped == 0
    return {record["source_id"]: record for record in records}


def ieeecalendar_records(min_year=2025, today=date(2026, 12, 17)):
    payload = tarball(FIXTURES / "ieeecalendar", "conference-calendar-main")
    files, commit = deadline_lists.tar_files(payload, "data")
    assert commit == "0123abcd"
    records, skipped = deadline_lists.ieeecalendar_records(files, FETCHED, CONFIG["ieeecalendar"], min_year,
                                                           commit, today=today)
    assert skipped == 0
    return {record["source_id"]: record for record in records}


def test_every_record_matches_the_raw_schema_and_is_json():
    for records in (ccfddl_records(), aideadlines_records(), secdeadlines_records(), ieeecalendar_records()):
        assert records
        for record in records.values():
            jsonschema.validate(record, SCHEMA)
            json.dumps(record, ensure_ascii=False)


def test_year_window_drops_old_editions():
    assert "bigdata24" not in ccfddl_records(2025)
    assert "bigdata25" in ccfddl_records(2025)
    assert "bigdata21" in ccfddl_records(None)
    assert "trustcom-2025" in secdeadlines_records(2025)
    assert "trustcom-2025" not in secdeadlines_records(2026)
    assert deadline_lists.min_year_for({"min_year_offset": -1}, date(2026, 12, 15)) == 2025
    assert deadline_lists.min_year_for({}, date(2026, 12, 15)) is None


def test_ccfddl_fields():
    record = ccfddl_records()["icic27"]
    assert record["source"] == "ccfddl"
    assert record["source_url"] == "https://github.com/ccfddl/ccf-deadlines/blob/HEAD/conference/MX/icic.yml"
    assert (record["title"], record["acronym"], record["year"]) == ("ICIC 2027", "ICIC", 2027)
    assert record["name"] == "International Conference on Intelligent Computing"
    assert record["location"] == "Jinan, China"
    assert record["when"] == "July 22-26, 2027"
    assert record["homepage"] == "http://ic-icc.cn/2027/index.php"
    assert record["topics"] == ["Interdiscipline/Mixture/Emerging"]
    assert record["extra"]["ranks"] == {"ccf": "C", "core": "N", "thcpl": "N"}
    assert record["extra"]["dblp"] == "icic"
    assert record["extra"]["commit"] == "0123abcd"
    assert record["original"]["series"]["title"] == "ICIC"
    assert record["original"]["edition"]["id"] == "icic27"
    assert [(m["type"], m["track"], m["at"], m["timezone"]) for m in record["milestones"]] == [
        ("submission", "main", "2027-03-15 23:59:59", "AoE"),
        ("notification", "main", "2027-04-22 23:59:59", "AoE"),
    ]
    assert record["milestones"][0]["comment"] == "Regular papers; rebuttal notification April 15, 2027"


def test_ccfddl_abstract_and_cycles():
    rtss = ccfddl_records()["rtss26"]
    assert [(m["type"], m["at"]) for m in rtss["milestones"]] == [
        ("abstract", "2026-05-21 23:59:59"), ("submission", "2026-05-26 23:59:59")]
    cloud21 = ccfddl_records(None)["cloud21"]
    assert [(m["type"], m["track"], m["timezone"]) for m in cloud21["milestones"]] == [
        ("submission", "cycle 1", "UTC+0"), ("submission", "cycle 2", "UTC+0")]
    assert cloud21["milestones"][0]["label"] == "deadline: Optional early submission"


def test_ccfddl_sub_names_from_types_file():
    types = b"- sub: MX\n  name: x\n  name_en: Mixed Test Name\n"
    payload = tarball(FIXTURES / "ccfddl", "ccf-deadlines-main", extra={
        "ccf-deadlines-main/conference/types.yml": types,
        "ccf-deadlines-main/README.md": b"not read",
        "ccf-deadlines-main/conference/../evil.yml": b"- title: X\n",
    })
    files, _ = deadline_lists.tar_files(payload, "conference")
    assert "conference/types.yml" in files and "README.md" not in files
    assert not any(".." in path for path in files)
    records, _, _ = deadline_lists.convert("ccfddl", payload, FETCHED, CONFIG["ccfddl"], 2026)
    assert {tuple(record["topics"]) for record in records} == {("Mixed Test Name",)}
    assert deadline_lists.ccf_sub_names(None)["SC"] == "Network and System Security"


def test_aideadlines_fields():
    records = aideadlines_records()
    aaai = records["aaai27"]
    assert aaai["source_url"] == ("https://github.com/huggingface/ai-deadlines/blob/HEAD/"
                                  "src/data/conferences/aaai.yml")
    assert (aaai["title"], aaai["acronym"], aaai["year"]) == ("AAAI 2027", "AAAI", 2027)
    assert aaai["name"] == "AAAI Conference on Artificial Intelligence"
    assert aaai["start"] == "2027-02-16" and aaai["end"] == "2027-02-23"
    types = [(m["type"], m["source_type"]) for m in aaai["milestones"]]
    assert ("submission", "paper") in types and ("abstract", "abstract") in types
    assert (None, "supplementary") in types and (None, "rebuttal_start") in types
    assert ("camera_ready", "camera_ready") in types
    assert aaai["topics"] == ["data-mining", "machine-learning", "natural-language-processing", "computer-vision"]
    inlg = records["inlg2026"]
    commitment = [m for m in inlg["milestones"] if m["source_type"] == "commitment_deadline"][0]
    assert commitment["type"] is None and commitment["label"] == "Pre-reviewed ARR commitment"


def test_aideadlines_location_keeps_states_out_of_country():
    records = aideadlines_records()
    aaai25 = records["aaai25"]
    assert aaai25["location"] == "Philadelphia, Pennsylvania"
    assert aaai25["city"] == "Philadelphia" and aaai25["country"] is None
    assert aaai25["extra"]["country_as_written"] == "Pennsylvania"
    assert records["ecir25"]["country"] is None
    assert records["ecir26"]["country"] == "The Netherlands"
    assert records["aaai26"]["country"] == "Singapore"


def test_aideadlines_rounds_and_zones():
    records = aideadlines_records()
    sgp = records["sgp26"]
    tracks = {(m["track"], m["type"]) for m in sgp["milestones"]}
    assert ("cycle 1", "submission") in tracks and ("cycle 2", "submission") in tracks
    euvip = records["euvip26"]
    assert {m["timezone"] for m in euvip["milestones"]} == {"UTC+02"}
    assert euvip["extra"]["timezone"] == "Europe/Luxembourg"


def test_secdeadlines_fields():
    records = secdeadlines_records()
    sp = records["s-p-oakland-2027"]
    assert sp["source_url"] == ("https://github.com/sec-deadlines/sec-deadlines.github.io/blob/HEAD/"
                                "_data/conferences.yml")
    assert (sp["title"], sp["acronym"], sp["year"]) == ("S&P (Oakland) 2027", "S&P (Oakland)", 2027)
    assert sp["when"] == "May 17-20, 2027"
    assert sp["kind"] == "conference"
    assert sp["topics"] == ["SEC", "PRIV"]
    assert sp["extra"]["ranks"] == ["ASTAR", "TOP4"]
    assert [(m["type"], m["track"], m["at"]) for m in sp["milestones"]] == [
        ("submission", "cycle 1", "2026-06-11 23:59"), ("submission", "cycle 2", "2026-11-17 23:59")]
    assert records["acm-sat-cps-2027"]["location"] == "Fort Collins, CO, USA"
    assert records["acm-sat-cps-2027"]["kind"] == "workshop"
    assert records["acns-isc-2027"]["when"] == "TBA (June 28 - July 1)"


def test_secdeadlines_ids_zones_and_rolling_deadlines():
    records = secdeadlines_records()
    assert {"sac-sacrypt-2027", "sac-sac-2027"} <= set(records)
    assert records["sac-sac-2027"]["milestones"][0]["timezone"] == "UTC-5"
    assert records["crypto-2026"]["milestones"][0]["timezone"] == "UTC-8"
    assert records["adiot-2026"]["milestones"][0]["timezone"] == "Asia/Shanghai"
    pets = records["pets-2027"]
    assert pets["milestones"] == []
    assert pets["extra"]["rolling_deadlines"][0] == "%Y-05-31 23:59"


def test_zone_and_year_helpers():
    assert deadline_lists.zone_text("Etc/GMT+12") == "UTC-12"
    assert deadline_lists.zone_text("Etc/GMT-8") == "UTC+8"
    assert deadline_lists.zone_text("Etc/GMT") == "UTC"
    assert deadline_lists.zone_text("Etc/UTC") == "UTC"
    assert deadline_lists.zone_text("AoE") == "AoE"
    assert deadline_lists.when_with_year("March 30-April 2", 2027) == "March 30-April 2, 2027"
    assert deadline_lists.when_with_year("July 5 - 9", 2027) == "July 5 - 9, 2027"
    assert deadline_lists.when_with_year("May 21, 2026", 2027) == "May 21, 2026"
    assert deadline_lists.when_with_year("June 16-17 or June 30-July 1 (tentative)", 2026) == \
        "June 16-17 or June 30-July 1 (tentative)"


def test_tab_after_colon_is_read():
    entries, skipped = deadline_lists.list_entries("- name: A\n  place: \tFort Collins\n  year: 2027\n", "x")
    assert skipped == 0 and entries[0]["place"] == "Fort Collins"
    entries, skipped = deadline_lists.list_entries("- name: A\n  year: 2027\n- name: [broken\n", "x")
    assert [entry["name"] for entry in entries] == ["A"] and skipped == 1


def test_unique_ids():
    records = [{"source_id": "a"}, {"source_id": "a"}, {"source_id": "b"}]
    assert deadline_lists.unique_ids(records) == ["a"]
    assert [record["source_id"] for record in records] == ["a", "a-2", "b"]


def as_candidate(record):
    """Candidate built by the normalizer's extract step from a raw record."""
    fields = {key: value for key, value in record.items() if key != "source"}
    return candidate(source=record["source"], official=False, **fields)


def test_candidates_through_the_real_extract_step():
    icic = as_candidate(ccfddl_records()["icic27"])
    assert (icic["acronym"], icic["year"]) == ("ICIC", 2027)
    assert [(m["type"], m["track"], m["at"], m["status"]) for m in icic["milestones"]] == [
        ("submission", "main", "2027-03-15T23:59:59-12:00", "tentative"),
        ("notification", "main", "2027-04-22T23:59:59-12:00", "tentative"),
    ]
    icic26 = as_candidate(ccfddl_records()["icic26"])
    assert icic26["milestones"][0]["at"] == "2026-04-04T12:00:00+08:00"
    aaai = as_candidate(aideadlines_records()["aaai27"])
    assert (aaai["acronym"], aaai["year"]) == ("AAAI", 2027)
    assert aaai["start"] == "2027-02-16" and aaai["end"] == "2027-02-23"
    kinds = [(m["type"], m["at"]) for m in aaai["milestones"]]
    assert ("submission", "2026-07-28T23:59:59-12:00") in kinds
    assert ("abstract", "2026-07-21T23:59:59-12:00") in kinds
    assert ("camera_ready", "2026-12-14T23:59:59-12:00") in kinds
    sp = as_candidate(secdeadlines_records()["s-p-oakland-2027"])
    assert (sp["acronym"], sp["year"]) == ("S&P (Oakland)", 2027)
    assert sp["start"] == "2027-05-17" and sp["end"] == "2027-05-20"
    assert [(m["track"], m["at"][:16]) for m in sp["milestones"]] == [
        ("cycle 1", "2026-06-11T23:59"), ("cycle 2", "2026-11-17T23:59")]
    sac = as_candidate(secdeadlines_records()["sac-sac-2027"])
    assert sac["milestones"][0]["at"] == "2026-10-02T23:59:00-05:00"


class FakeAnswer:
    """Minimal ``urlopen`` answer with a binary body."""

    def __init__(self, body, status=200, content_type="application/x-gzip", headers=None):
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        for key, value in (headers or {}).items():
            self.headers[key] = value
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_opener(pages, seen):
    def opener(request, timeout):
        seen.append(request.full_url)
        status, body, content_type = pages.get(request.full_url, (404, b"", "text/plain"))
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "x", Message(), io.BytesIO(b""))
        return FakeAnswer(body, status, content_type, {"ETag": '"v1"'})
    return opener


def test_fetch_writes_records_and_keeps_tarball_bytes(tmp_path):
    payload = tarball(FIXTURES / "aideadlines", "ai-deadlines-main")
    url = CONFIG["aideadlines"]["url"]
    pages = {url: (200, payload, "application/x-gzip")}
    seen = []
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda _: None,
                          opener=deadline_lists.binary_opener(fake_opener(pages, seen)))
    assert deadline_lists.body_bytes(client.get(url)) == payload
    result = deadline_lists.fetch_source("aideadlines", CONFIG["aideadlines"], client, tmp_path / "raw")
    assert result["status"] == 200 and result["records"] > 0 and result["commit"] == "0123abcd"
    lines = Path(result["path"]).read_text(encoding="utf-8").splitlines()
    assert len(lines) == result["records"]
    assert Path(result["path"]).parent.name == "aideadlines"
    assert "https://codeload.github.com/robots.txt" in seen
    assert deadline_lists.client_for(CONFIG["ccfddl"]).cache_dir is None
    assert deadline_lists.client_for(CONFIG["secdeadlines"]).cache_dir is not None


def test_fetch_without_editions_fails(tmp_path):
    payload = tarball(FIXTURES / "secdeadlines", "ai-deadlines-main")
    url = CONFIG["aideadlines"]["url"]
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda _: None,
                          opener=deadline_lists.binary_opener(fake_opener({url: (200, payload, "x")}, [])))
    result = deadline_lists.fetch_source("aideadlines", CONFIG["aideadlines"], client, tmp_path)
    assert result["path"] is None and "no editions" in result["error"]
    assert not any(tmp_path.rglob("*.jsonl"))


def test_run_fetch_reports_failures_and_skips_disabled(tmp_path, capsys):
    pages = {}
    client = PoliteClient(cache_dir=None, min_delay=0, sleep=lambda _: None,
                          opener=deadline_lists.binary_opener(fake_opener(pages, [])), retries=0)
    code = deadline_lists.run_fetch(["all"], CONFIG, client, tmp_path)
    output = capsys.readouterr().out
    assert code == 1
    assert "ccfddl: FAILED, status 404" in output
    assert "secdeadlines: disabled" in output
    assert "status counts" in output


def test_config_keeps_secdeadlines_off():
    raw = yaml.safe_load(deadline_lists.CONFIG_PATH.read_text(encoding="utf-8"))
    assert raw["secdeadlines"]["enabled"] is False
    assert raw["ccfddl"]["enabled"] is True and raw["aideadlines"]["enabled"] is True


def test_aideadlines_track_entry_joins_the_main_edition():
    files = {"src/data/conferences/emnlp.yml": """
- title: EMNLP
  year: 2026
  id: emnlp26
  full_name: Conference on Empirical Methods in Natural Language Processing
  deadlines:
    - {type: paper, label: Paper submission, date: '2026-05-25 23:59:59'}
- title: EMNLP (Industry Track)
  year: 2026
  id: emnlp26-industry
  full_name: Conference on Empirical Methods in Natural Language Processing
  deadlines:
    - {type: paper, label: Industry paper submission, date: '2026-07-10 23:59:59'}
"""}
    records, skipped = deadline_lists.aideadlines_records(files, FETCHED, CONFIG["aideadlines"], countries={})
    assert skipped == 0
    by_id = {record["source_id"]: record for record in records}
    assert by_id["emnlp26-industry"]["acronym"] == "EMNLP"
    assert [m["track"] for m in by_id["emnlp26-industry"]["milestones"]] == ["industry"]
    assert [m["track"] for m in by_id["emnlp26"]["milestones"]] == ["main"]


def test_start_of_another_year_is_dropped():
    assert deadline_lists.dates_fit_edition(2026, "2026-05-04")
    assert deadline_lists.dates_fit_edition(2027, "2026-12-30")
    assert not deadline_lists.dates_fit_edition(2026, "2025-05-04")
    assert deadline_lists.dates_fit_edition(2026, None)


@pytest.mark.parametrize("label, given, expected", [
    ("Paper submission deadline", "submission", (None, "submission")),
    ("Tutorial proposals deadline", "submission", ("tutorials", "submission")),
    ("Rising Stars Award applications", "submission", ("rising-stars", "submission")),
    ("Spotlight Track submission deadline", "submission", ("spotlight", "submission")),
    ("Final decisions (Proceedings and Spotlight)", "notification", (None, "notification")),
    ("Review deadline", "notification", (None, None)),
    ("Paper submission (short papers)", "submission", ("short-papers", "submission")),
    ("Abstract submission (full papers)", "abstract", (None, "abstract")),
    ("Paper submission (Second Cycle)", "submission", ("cycle 2", "submission")),
    ("Camera-Ready Deadline (Round 1)", "camera_ready", ("cycle 1", "camera_ready")),
    ("Phase I notification", "notification", ("phase 1", "notification")),
    ("Final acceptance/rejection notices", "notification", (None, "notification")),
    ("Revision Deadline", "submission", (None, None)),
    ("Revised version deadline", "camera_ready", (None, None)),
    ("Paper video submission deadline", "submission", (None, None)),
    ("Technical Papers submission form deadline", "submission", (None, None)),
    ("Technical Papers deadline", "submission", (None, "submission")),
    ("Demo / Doctoral Consortium paper / Industry Day / tutorial proposal deadline", "submission",
     ("demos", "submission")),
    ("AI Art Acceptance Notification", "notification", ("art", "notification")),
])
def test_aideadlines_programmes_and_rounds(label, given, expected):
    # The list types the deadlines of every programme as submissions and
    # notifications; only the main papers stay on the main track.
    assert deadline_lists.ai_track_and_type(label, given) == expected


def test_aideadlines_single_fields_do_not_repeat_the_list():
    entry = {"deadlines": [{"type": "abstract", "label": "Abstract Submission", "date": "2025-11-07 23:59:59"},
                           {"type": "paper", "label": "Paper Submission", "date": "2025-11-13 23:59:59"}],
             "abstract_deadline": "2025-11-07 23:59:59", "deadline": "2025-11-13 23:59:59"}
    items = deadline_lists.ai_milestones(entry)
    assert [(item["type"], item["at"]) for item in items] == [
        ("abstract", "2025-11-07 23:59:59"), ("submission", "2025-11-13 23:59:59")]


def test_ieeecalendar_editions_get_their_own_deadline():
    records = ieeecalendar_records()
    icc = records["icc-2027"]
    assert (icc["acronym"], icc["year"], icc["start"], icc["end"]) == ("ICC", 2027, "2027-05-30", "2027-06-03")
    assert icc["name"] == "IEEE International Conference on Communications"
    assert icc["topics"] == ["Communications"] and icc["extra"]["size"] == "flagship"
    assert icc["source_url"] == "https://github.com/klb2/conference-calendar/blob/HEAD/data/comsoc.yml"
    # The workshop programme on the same site is a track of ICC, not an event.
    assert [(m["type"], m["track"], m["at"]) for m in icc["milestones"]] == [
        ("submission", "main", "2026-10-30"), ("submission", "workshops", "2027-01-17")]
    assert not any(record["acronym"] in ("ICC Workshops", "GC Wkshps") for record in records.values())
    assert [(m["track"], m["at"]) for m in records["globecom-2026"]["milestones"]] == [
        ("main", "2026-05-03"), ("workshops", "2026-08-19")]
    # ITW 2026 (November) and ITW 2027 (April): the October deadline is the
    # call of the April edition, one month is too short for November.
    assert records["itw-2026"]["milestones"][0]["at"] == "2026-05-10"
    assert records["itw-2027"]["milestones"][0]["at"] == "2026-10-11"
    # A typing slip with the end before the start keeps the start only.
    assert (records["spawc-2026"]["start"], records["spawc-2026"]["end"]) == ("2026-09-06", None)
    assert "icc-2024" not in records


def test_ieeecalendar_homepage_only_for_the_edition_it_shows():
    records = ieeecalendar_records()
    # A stable address goes to the next edition only.
    assert records["icc-2027"]["homepage"] == "https://www.ieee-icc.org/"
    assert records["icc-2026"]["homepage"] is None
    # An address with a year goes to that year only.
    assert records["icassp-2027"]["homepage"] == "https://2027.ieeeicassp.org/"
    assert records["icassp-2026"]["homepage"] is None
    assert records["spawc-2026"]["homepage"] == "https://2026.ieeespawc.org/"
    assert records["itw-2027"]["homepage"] is None
    assert deadline_lists.url_year("https://mlsp26.ieeesps.org/") == 2026
    assert deadline_lists.url_year("https://www.ieee-itsc.org/2027") == 2027
    assert deadline_lists.url_year("https://ieee-isit.org") is None
    assert deadline_lists.site_host("http://www.ieee-wcnc.org/") == "ieee-wcnc.org"


def test_ieeecalendar_drops_far_dates_without_a_call():
    records = ieeecalendar_records()
    # ICASSP 2028 and 2029 have dates but no call yet, more than 400 days out.
    assert "icassp-2028" not in records and "icassp-2029" not in records
    later = ieeecalendar_records(today=date(2027, 6, 1))
    assert "icassp-2028" in later and later["icassp-2028"]["milestones"] == []


def test_ieeecalendar_through_the_real_extract_step():
    icc = as_candidate(ieeecalendar_records()["icc-2027"])
    assert (icc["acronym"], icc["year"]) == ("ICC", 2027)
    main = [m for m in icc["milestones"] if m["track"] == "main"]
    assert main[0]["type"] == "submission" and main[0]["status"] == "tentative"
    assert main[0]["at"].startswith("2026-10-30")


def test_ieeecalendar_is_on_and_converts_through_convert():
    raw = yaml.safe_load(deadline_lists.CONFIG_PATH.read_text(encoding="utf-8"))
    assert raw["ieeecalendar"]["enabled"] is True and raw["ieeecalendar"]["license"] == "GPL-3.0"
    payload = tarball(FIXTURES / "ieeecalendar", "conference-calendar-main")
    records, skipped, commit = deadline_lists.convert("ieeecalendar", payload, FETCHED, CONFIG["ieeecalendar"], 2025)
    assert records and skipped == 0 and commit == "0123abcd"


def test_list_file_on_github_is_never_a_homepage():
    # Editions the list gives no homepage for keep none: the list's own file
    # on github.com would give them all one site and pair them as duplicates.
    icc = as_candidate(ieeecalendar_records()["icc-2026"])
    assert icc["homepage"] is None and icc["site"] == ""
