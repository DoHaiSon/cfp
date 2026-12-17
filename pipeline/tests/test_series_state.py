"""The list of every series seen (data/state/series.json)."""

import json
from datetime import date

from pipeline.adapters import official_pages as official
from pipeline.normalize import build, series_state
from pipeline.tests.test_official_pages import FakeClient


def test_url_template_from_the_year_in_the_address():
    assert series_state.url_template("https://iccais.info/2026", 2026, "ICCAIS") == "https://iccais.info/{year}"
    assert (series_state.url_template("https://conf.researchr.org/home/icse-2027", 2027, "ICSE")
            == "https://conf.researchr.org/home/icse-{year}")
    assert series_state.url_template("https://icnp26.cs.ucr.edu/", 2026, "ICNP") == "https://icnp{yy}.cs.ucr.edu/"
    # Another year in the address, no year at all, or a two-digit number
    # that does not follow the acronym: no template.
    assert series_state.url_template("https://x.org/2026/archive-2025", 2026, "X") is None
    assert series_state.url_template("https://iccais.info/", 2026, "ICCAIS") is None
    assert series_state.url_template("https://example.org/page26", 2026, "ICCAIS") is None
    assert series_state.url_template("https://iccais.info/2025", 2026, "ICCAIS") is None


def test_stable_homepage_has_no_year():
    assert series_state.stable_homepage("https://www.ndss-symposium.org/") == "https://www.ndss-symposium.org/"
    assert series_state.stable_homepage("https://www.ndss-symposium.org/ndss2027/") is None
    assert series_state.stable_homepage("mailto:a@b.c") is None


def edition(series_id, year, homepage, sources=("wikicfp",), kind="conference"):
    return {"id": f"{series_id}-{year}", "series_id": series_id, "acronym": series_id.upper(), "year": year,
            "name": f"{series_id.upper()} Conference", "kind": {"value": kind}, "homepage": homepage,
            "topics": {"value": ["control"]}, "parent_id": None,
            "sources": [{"source": source} for source in sources]}


def test_update_keeps_series_no_source_lists_any_more():
    first = series_state.update({}, [edition("iccais", 2026, "https://iccais.info/2026", ("official",)),
                                     edition("old", 2025, "https://old.example.org/")], "2026-12-17")
    assert first["iccais"]["url_template"] == "https://iccais.info/{year}"
    assert first["old"]["stable_homepage"] == "https://old.example.org/"
    second = series_state.update(first, [edition("iccais", 2027, "https://iccais.info/2027", ("wikicfp",))],
                                 "2027-01-04")
    assert set(second) == {"iccais", "old"}
    assert second["old"] == first["old"]
    iccais = second["iccais"]
    assert iccais["years"] == [2026, 2027] and iccais["latest_year"] == 2027
    assert iccais["latest_edition"] == "iccais-2027"
    assert iccais["sources"] == ["official", "wikicfp"]
    assert iccais["first_seen"] == "2026-12-17"
    assert iccais["homepages"] == {"2026": "https://iccais.info/2026", "2027": "https://iccais.info/2027"}


def test_update_does_not_go_back_to_an_older_edition():
    first = series_state.update({}, [edition("a", 2027, "https://a.example.org/2027")], "2026-12-17")
    second = series_state.update(first, [edition("a", 2026, "https://a.example.org/2026")], "2026-12-24")
    assert second["a"]["latest_year"] == 2027 and second["a"]["latest_edition"] == "a-2027"
    assert second["a"]["years"] == [2026, 2027]


def test_write_and_load_round_trip(tmp_path):
    entries = series_state.update({}, [edition("a", 2027, "https://a.example.org/")], "2026-12-17")
    path = tmp_path / "state" / "series.json"
    series_state.write(path, entries)
    stored = json.loads(path.read_text())
    assert stored["schema"] == "cfp.series/1" and stored["count"] == 1
    assert series_state.load(path) == entries
    assert series_state.load(tmp_path / "missing.json") == {}


def test_normalization_writes_and_keeps_the_list(fixture_root):
    state = fixture_root / "data" / "state" / "series.json"
    series_state.write(state, {"gone": {"acronym": "GONE", "name": "Gone Conference", "years": [2024],
                                        "latest_year": 2024}})
    result = build.run(fixture_root, generated_at="2026-12-15T00:00:00Z")
    stored = series_state.load(state)
    assert stored == result["series"]
    assert "gone" in stored
    published = {item["series_id"] for item in result["index"]["editions"] if item["series_id"]}
    assert published <= set(stored)
    # A second run on the same data writes the same file.
    before = state.read_text()
    build.run(fixture_root, generated_at="2026-12-22T00:00:00Z")
    assert state.read_text() == before


LISTED = {
    "iccais": {"acronym": "ICCAIS", "name": "International Conference on Control, Automation and Information Sciences",
               "kind": "conference", "years": [2026], "latest_year": 2026,
               "url_template": "https://iccais.info/{year}", "stable_homepage": None, "topics": ["control"]},
    "stable": {"acronym": "STAB", "name": "Stable Conference", "kind": "workshop", "years": [2026],
               "latest_year": 2026, "url_template": None, "stable_homepage": "https://stab.example.org/"},
    "done": {"acronym": "DONE", "name": "Done Conference", "years": [2026], "latest_year": 2026,
             "url_template": "https://done.example.org/{year}"},
    "dormant": {"acronym": "DORM", "name": "Dormant Conference", "years": [2019], "latest_year": 2019,
                "url_template": "https://dorm.example.org/{year}"},
    "edas": {"acronym": "EDASC", "name": "On EDAS", "years": [2026], "latest_year": 2026,
             "stable_homepage": "https://edas.info/web/edasc/"},
    "nothing": {"acronym": "NOTH", "name": "No address", "years": [2026], "latest_year": 2026},
}


def test_listed_targets_look_for_the_next_edition():
    published = [{"id": "done-2027", "series_id": "done", "year": 2027}]
    targets = official.listed_targets(LISTED, published, date(2026, 12, 21))
    assert [(target["series"]["slug"], target["url"], target["years"]) for target in targets] == [
        ("iccais", "https://iccais.info/2027", [2027]),
        ("stable", "https://stab.example.org/", [2027]),
    ]
    assert targets[1]["series"]["kind"] == "workshop"
    # Before October the current year is wanted too, when newer than the
    # newest edition seen.
    targets = official.listed_targets({"x": dict(LISTED["iccais"], latest_year=2025)}, [], date(2026, 5, 1))
    assert [target["url"] for target in targets] == ["https://iccais.info/2026", "https://iccais.info/2027"]
    # A series read as a reference series is not read twice.
    assert official.listed_targets(LISTED, published, date(2026, 12, 21), taken={"iccais"})[0]["url"] == \
        "https://stab.example.org/"


def test_run_reads_the_next_edition_of_a_listed_series():
    page_2027 = ("<html><body><h1>ICCAIS 2027</h1><p>Hanoi, Vietnam</p><h2>Important dates</h2>"
                 "<ul><li>Paper submission: June 30, 2027</li><li>Notification: August 31, 2027</li></ul>"
                 "</body></html>")
    # The stable homepage still shows last year's edition: no record.
    old_page = "<html><body><h1>STAB 2026</h1><p>Submission: 1 May 2026. See you in 2027!</p></body></html>"
    client = FakeClient({"https://iccais.info/2027": (200, page_2027),
                         "https://stab.example.org/": (200, old_page)})
    lines = []
    records, _ = official.run(client, date(2026, 12, 21), [], [], "2026-12-21T02:00:00Z", max_requests=20,
                              log=lines.append, listed={key: LISTED[key] for key in ("iccais", "stable")})
    assert [record["source_id"] for record in records] == ["iccais-2027"]
    record = records[0]
    assert record["year"] == 2027 and record["country"] is None
    assert record["homepage"] == "https://iccais.info/2027"
    assert any(item["type"] == "submission" for item in record["milestones"])
    assert any("stable" in line and "no edition" in line for line in lines)
