"""Tests of the published data audit (pipeline/audit.py)."""

import json

import pytest
import yaml

from pipeline import audit
from pipeline.tests.conftest import REPO


def edition(edition_id, year=2027, start="2027-06-10", end="2027-06-12", milestones=(), **fields):
    """Detail file of one edition with sensible defaults.

    Parameters
    ----------
    edition_id
        Edition id; the series id is the part before the year.
    year, start, end
        Edition year and event dates.
    milestones
        ``(type, at)`` or ``(type, at, track)`` tuples.
    **fields
        Other fields, replacing the defaults.
    """
    tracks = {}
    for item in milestones:
        kind, at = item[0], item[1]
        track = item[2] if len(item) > 2 else "main"
        tracks.setdefault(track, []).append({"type": kind, "at": at, "status": "confirmed"})
    data = {
        "id": edition_id,
        "series_id": edition_id.rsplit("-", 1)[0],
        "acronym": edition_id.rsplit("-", 1)[0].upper(),
        "year": year,
        "start": start,
        "end": end,
        "name": "Test conference",
        "parent_id": None,
        "flags": [],
        "location_raw": "Hanoi, Vietnam",
        "city": "Hanoi",
        "country": {"value": "VN", "status": "resolved", "method": "text_country"},
        "topics": {"value": ["networking"], "status": "resolved", "method": "keyword_rule"},
        "rank_latest": {"source": "ICORE2026", "rank": None, "match": "none"},
        "rankings": {},
        "tracks": [{"id": track, "milestones": items} for track, items in tracks.items()],
    }
    data.update(fields)
    return data


def write_public(folder, editions, index_only=(), skip_index=()):
    """Write index.json and editions/*.json for the given editions."""
    (folder / "editions").mkdir(parents=True)
    entries = []
    for item in list(editions) + list(index_only):
        if item["id"] in skip_index:
            continue
        entries.append({key: item.get(key) for key in
                        ("id", "series_id", "acronym", "year", "start", "end", "flags", "country", "topics")})
    (folder / "index.json").write_text(json.dumps({"generated_at": "2026-12-15T00:00:00Z", "editions": entries}))
    for item in editions:
        (folder / "editions" / f"{item['id']}.json").write_text(json.dumps(item))
    return folder


@pytest.fixture()
def config():
    """Settings of the repository."""
    return audit.load_config(REPO / "data" / "taxonomy" / "audit.yaml")


def ids(report, check):
    """Ids reported by one check."""
    return [item["id"] for item in report["checks"][check]["items"]]


def test_clean_edition_has_no_findings(tmp_path, config):
    good = edition("good-2027", milestones=[("abstract", "2027-02-01T23:59:00-12:00"),
                                            ("submission", "2027-02-08T23:59:00-12:00"),
                                            ("notification", "2027-04-01T23:59:00-12:00"),
                                            ("camera_ready", "2027-05-01T23:59:00-12:00")])
    report = audit.run(write_public(tmp_path, [good]), config, 2026)
    assert report["errors"] == 0
    assert report["warnings"] == 0
    assert all(item["count"] == 0 for item in report["checks"].values())
    assert report["failed"] is False


def test_event_date_checks(tmp_path, config):
    editions = [
        edition("backwards-2027", start="2027-06-12", end="2027-06-10"),
        edition("long-2027", start="2027-06-01", end="2027-08-01"),
        edition("wrongyear-2027", start="2026-09-01", end="2026-09-03"),
        edition("december-2027", start="2026-12-30", end="2027-01-02"),
        edition("january-2026", year=2026, start="2027-01-05", end="2027-01-07"),
        edition("garbled-2027", start="June 2027", end=None),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    assert ids(report, "end_before_start") == ["backwards-2027"]
    assert ids(report, "event_too_long") == ["long-2027"]
    assert ids(report, "start_year_mismatch") == ["wrongyear-2027"]
    assert ids(report, "bad_date") == ["garbled-2027"]
    assert report["errors"] == 2
    assert report["failed"] is True


def test_deadline_checks(tmp_path, config):
    editions = [
        edition("afterend-2027", milestones=[("submission", "2027-07-01T23:59:00-12:00")]),
        edition("afterstart-2027", milestones=[("submission", "2027-06-11T23:59:00-12:00")]),
        edition("latenote-2027", milestones=[("submission", "2027-02-01T23:59:00-12:00"),
                                             ("notification", "2027-06-20T23:59:00-12:00")]),
        edition("early-2027", milestones=[("submission", "2024-01-01T23:59:00-12:00")]),
        edition("order-2027", milestones=[("abstract", "2027-03-01T23:59:00-12:00"),
                                          ("submission", "2027-02-01T23:59:00-12:00")]),
        edition("track-2027", milestones=[("submission", "2027-06-11T23:59:00-12:00", "late track")]),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    assert ids(report, "deadline_after_end") == ["afterend-2027"]
    assert ids(report, "deadline_after_start") == ["afterstart-2027"]
    assert ids(report, "notification_after_start") == ["latenote-2027"]
    assert ids(report, "deadline_too_early") == ["early-2027"]
    assert ids(report, "milestone_order") == ["order-2027"]
    assert report["checks"]["milestone_order"]["items"][0]["problem"] == "abstract after submission"


def test_flagged_and_hidden_errors_do_not_fail(tmp_path, config):
    editions = [
        edition("flagged-2027", flags=["deadline_after_event"],
                milestones=[("submission", "2027-07-01T23:59:00-12:00")]),
        edition("hidden-2027", start="2027-06-12", end="2027-06-10", flags=["test_or_mockup"]),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    assert report["checks"]["deadline_after_end"]["items"][0]["flagged"] == "deadline_after_event"
    assert report["checks"]["end_before_start"]["items"][0]["hidden"] is True
    assert report["errors"] == 0
    assert report["errors_hidden_or_flagged"] == 2
    assert report["failed"] is False


def test_value_checks(tmp_path, config):
    editions = [
        edition("oddrank-2027", rank_latest={"source": "ICORE2026", "rank": "National: India", "match": "acronym"}),
        edition("goodrank-2027", rank_latest={"source": "ICORE2026", "rank": "A*", "match": "title"}),
        edition("notopic-2027", topics={"value": [], "status": "unknown", "method": None}),
        edition("nocountry-2027", country={"value": None, "status": "ambiguous", "method": None}, city=None),
        edition("nocity-2027", city=None),
        edition("citystate-2027", city=None, location_raw="Singapore",
                country={"value": "SG", "status": "resolved", "method": "text_country"}),
        edition("online-2027", city=None, location_raw="Online, virtual",
                country={"value": "ONLINE", "status": "resolved", "method": "online"}),
        edition("noplace-2027", city=None, location_raw=None,
                country={"value": None, "status": "unknown", "method": None}),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    assert ids(report, "rank_not_canonical") == ["oddrank-2027"]
    assert ids(report, "topics_empty") == ["notopic-2027"]
    assert ids(report, "country_unresolved") == ["nocountry-2027"]
    assert ids(report, "city_missing") == ["nocity-2027"]


def test_location_checks_skip_placeholders_and_regions(tmp_path, config):
    us = {"value": "US", "status": "resolved", "method": "text_country"}
    editions = [
        edition("tbd-2027", city=None, location_raw="TBD", country={"value": None, "status": "unknown", "method": "empty"}),
        edition("state-2027", city=None, location_raw="Arizona, USA", country=us),
        edition("fullwidth-2027", city=None, location_raw="Nanjing， China",
                country={"value": "CN", "status": "resolved", "method": "text_country"}),
        edition("venue-2027", city=None, location_raw="Hilton Resort, Arizona, USA", country=us),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    assert ids(report, "country_unresolved") == []
    assert ids(report, "city_missing") == ["fullwidth-2027", "venue-2027"]


def test_index_mismatch(tmp_path, config):
    both = edition("both-2027")
    drifted = edition("drift-2027")
    lonely = edition("lonely-2027")
    folder = write_public(tmp_path, [both, drifted], index_only=[lonely])
    index = json.loads((folder / "index.json").read_text())
    for entry in index["editions"]:
        if entry["id"] == "drift-2027":
            entry["start"] = "2027-06-09"
    (folder / "index.json").write_text(json.dumps(index))
    (folder / "editions" / "orphan-2027.json").write_text(json.dumps(edition("orphan-2027")))
    report = audit.run(folder, config, 2026)
    problems = {(item["id"], item["problem"]) for item in report["checks"]["index_mismatch"]["items"]}
    assert problems == {
        ("lonely-2027", "in index.json but no detail file"),
        ("orphan-2027", "detail file not in index.json"),
        ("drift-2027", "start differs"),
    }


def test_duplicates_and_astar(tmp_path, config):
    newest = config["astar_tables"][0]
    astar = {newest: {"rank": "A*", "match": "title", "title": "Big"}}
    editions = [
        edition("same-2027", start="2027-05-01", end="2027-05-03"),
        edition("same-1234-2027", acronym="SAME", start="2027-09-01", end="2027-09-03"),
        edition("twin-2027", start="2027-05-01", end="2027-05-03"),
        edition("twin-9999-2027", acronym="TWIN", start="2027-05-01", end="2027-05-03"),
        edition("big-2024", year=2024, start="2024-05-01", end="2024-05-03", rankings=astar),
        edition("big-2025", year=2025, start="2025-05-01", end="2025-05-03", rankings=astar),
        edition("fresh-2027", rankings=astar),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    duplicates = report["checks"]["possible_duplicate"]["items"]
    assert [item["editions"] for item in duplicates] == [["same-1234-2027", "same-2027"]]
    assert report["checks"]["astar_missing_recent"]["items"] == [
        {"id": "big", "table": newest, "latest_year": 2025}]


def test_duplicates_told_apart_are_not_reported(tmp_path, config):
    """Same acronym and year, but a different ranking row, name or place and time."""
    newest = config["astar_tables"][0]
    usa = {"value": "US", "status": "resolved", "method": "text_country"}
    editions = [
        # ACM FSE and Fast Software Encryption: different rows of one table.
        edition("fse-2026", start="2026-07-07", name="Foundations of Software Engineering",
                rankings={newest: {"rank": "A*", "match": "fuzzy_title", "title": "Foundations of SE"}}),
        edition("fse-f39d-2026", acronym="FSE", start="2026-03-23", name="Foundations of Software Engineering",
                rankings={newest: {"rank": "B", "match": "fuzzy_title", "title": "Fast Software Encryption"}}),
        # ICSE and an unrelated ICSE: nothing distinctive in common, other sites.
        edition("icse-2026", start="2026-04-15", name="International Conference on Software Engineering",
                homepage="https://conf.researchr.org/home/icse-2026"),
        edition("icse-0c1f-2026", acronym="ICSE", start="2026-12-11",
                name="3rd International Conference on Intelligent Communication, Sensing and Electromagnetics"),
        # One workshop at two conferences, months apart in two countries.
        edition("safe-2027", start="2027-02-22", name="Third Workshop on Synthetic & Adversarial ForEnsics"),
        edition("safe-2027-95b5", acronym="SAFE", start="2027-06-29", country=usa,
                name="Synthetic & Adversarial ForEnsics (ICAD AI Assurance Track)"),
        # A track published as its own edition: other name, same site. Reported.
        edition("aires-2027", start="2027-03-22", homepage="https://2027.aires-symposium.org/",
                name="International Symposium on AI Risks in Education and Safeguards"),
        edition("aires-aea9-2027", acronym="AIRES", start="2027-03-21", homepage="https://2027.aires-symposium.org/",
                name="AIRES 2027 Poster Track"),
        # Same name a day apart in two countries (one source got the place wrong). Reported.
        edition("iot-2027", start="2027-05-01", name="Internet of Things Conference"),
        edition("iot-12ab-2027", acronym="IOT", start="2027-05-02", country=usa, name="Internet of Things Conference"),
    ]
    report = audit.run(write_public(tmp_path, editions), config, 2026)
    duplicates = report["checks"]["possible_duplicate"]["items"]
    assert [item["editions"] for item in duplicates] == [["aires-2027", "aires-aea9-2027"],
                                                        ["iot-12ab-2027", "iot-2027"]]


def test_main_writes_report_and_exit_code(tmp_path, monkeypatch):
    public = write_public(tmp_path / "public", [edition("backwards-2027", start="2027-06-12", end="2027-06-10")])
    out = tmp_path / "review" / "audit.json"
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    config = tmp_path / "audit.yaml"
    config.write_text("max_errors: 1\n")
    args = ["--public", str(public), "--out", str(out), "--config", str(config), "--year", "2026"]
    assert audit.main(args) == 0
    report = json.loads(out.read_text())
    assert report["errors"] == 1 and report["max_errors"] == 1
    assert "## Data audit" in summary.read_text()
    config.write_text("max_errors: 0\n")
    assert audit.main(args) == 1
    first = out.read_text()
    audit.main(args)
    assert out.read_text() == first, "same data must give the same file"


def test_repository_config_is_complete():
    config = audit.load_config(REPO / "data" / "taxonomy" / "audit.yaml")
    assert set(audit.DEFAULTS) <= set(config)
    assert config["max_errors"] >= 0


def test_astar_tables_follow_ranking_sources(tmp_path):
    taxonomy = tmp_path / "taxonomy"
    taxonomy.mkdir()
    (taxonomy / "audit.yaml").write_text("max_errors: 0\n")
    sources = (REPO / "data" / "taxonomy" / "ranking_sources.yaml").read_text()
    (taxonomy / "ranking_sources.yaml").write_text(sources)
    current = audit.load_config(taxonomy / "audit.yaml")["astar_tables"]
    assert len(current) == 2
    newest = max(int(source["year"]) for source in yaml.safe_load(sources))
    new_line = (f"- {{id: ICORE{newest + 1}, family: CORE, year: {newest + 1}, label: ICORE {newest + 1}, "
                "latest: true, refresh: yearly}\n")
    (taxonomy / "ranking_sources.yaml").write_text(new_line + sources)
    config = audit.load_config(taxonomy / "audit.yaml")
    assert config["astar_tables"] == [f"ICORE{newest + 1}", current[0]]

    astar = {f"ICORE{newest + 1}": {"rank": "A*", "match": "title", "title": "Big"}}
    editions = [edition("big-2024", year=2024, start="2024-05-01", end="2024-05-03", rankings=astar)]
    report = audit.run(write_public(tmp_path / "public", editions), config, newest + 1)
    assert ids(report, "astar_missing_recent") == ["big"]

    (taxonomy / "audit.yaml").write_text("astar_tables: [CORE2008]\n")
    assert audit.load_config(taxonomy / "audit.yaml")["astar_tables"] == ["CORE2008"]


def test_rank_joins_and_merges_are_listed(tmp_path, config):
    raw = tmp_path / "raw"
    (raw / "rankings").mkdir(parents=True)
    (raw / "rankings" / "ICORE2026.csv").write_text(
        '921,"International Conference on Advanced and Trusted Computing",ATC,ICORE2026,C,No,4604,,\n'
        '39,"Measurement and Modeling of Computer Systems",SIGMETRICS,ICORE2026,A*,Yes,4612,,\n'
        '1763,"Static Analysis Symposium",SAS,ICORE2026,A,Yes,4612,,\n')
    (raw / "wikicfp").mkdir()
    records = [
        {"source": "wikicfp", "source_id": "1", "acronym": "ICBIP",
         "name": "International Conference on Biomedical Signal and Image Processing"},
        {"source": "wikicfp", "source_id": "2", "acronym": "ICSIP",
         "name": "International Conference on Signal and Image Processing"},
        {"source": "wikicfp", "source_id": "3", "acronym": "TheWebConf",
         "name": "ACM TheWebConf 2027 Conference Short Papers"},
    ]
    (raw / "wikicfp" / "2026-12-01.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records))
    sources = [{"id": "ICORE2026", "latest": True}]

    def ranked(table_result):
        return {"ICORE2026": table_result}

    editions = [
        edition("atc-2027", name="International Conference on Advanced Technologies for Communications",
                rankings=ranked({"rank": None, "match": "none", "title": None})),
        edition("sigmetrics-2027", name="ACM Special Interest Group on Measurement and Evaluation",
                rankings=ranked({"rank": "A*", "match": "override",
                                 "title": "Measurement and Modeling of Computer Systems"})),
        edition("sas-2027", name="International Static Analysis Symposium",
                rankings=ranked({"rank": None, "match": "override", "title": None})),
        edition("icbip-2027", name="International Conference on Biomedical Signal and Image Processing",
                sources=[{"ref": "wikicfp:1"}, {"ref": "wikicfp:2"}]),
        edition("www-2027", name="The Web Conference 2027", sources=[{"ref": "wikicfp:3"}]),
    ]
    report = audit.run(write_public(tmp_path / "public", editions), config, 2026, raw, sources)
    assert ids(report, "rank_title_mismatch") == ["atc"]
    assert ids(report, "rank_override_blocks") == ["sas"]
    assert ids(report, "rank_join_weak") == []  # an override someone checked
    assert ids(report, "merge_title_mismatch") == ["icbip-2027"]
    joins = {entry["series"]: entry["joins"] for entry in report["rank_joins"]["items"]}
    assert joins["atc"][0]["match"] == "withheld" and joins["atc"][0]["agreement"] == "different"
    assert joins["sigmetrics"][0]["joined"] and joins["sigmetrics"][0]["ranks"] == {"ICORE2026": "A*"}
    assert report["rank_joins"]["joins"] == 1 and report["rank_joins"]["withheld"] == 1
    merged = {entry["edition"]: entry["records"] for entry in report["merges"]["items"]}
    assert merged["www-2027"][0]["agreement"] == "same"  # TheWebConf read as "The Web Conf"
    assert [record["acronym"] for record in merged["icbip-2027"]] == ["ICSIP"]
    assert report["errors"] == 0
