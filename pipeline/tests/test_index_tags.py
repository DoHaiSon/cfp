"""Indexing tags that organisers append to an acronym or name ("ICTC--SCI").

WikiCFP postings by some organisers carry the index of their proceedings in
the event's acronym and name: "ICTC--SCI 2027 : 2027 8th Information
Communication Technologies Conference (ICTC 2027)--SCI". The event is ICTC,
and its id must be ictc-2027, not ictcsci-2027. The tags are listed in
data/taxonomy/index_tags.yaml.
"""

import json
import shutil

import pytest

from pipeline.normalize import build
from pipeline.normalize.extract import split_title
from pipeline.normalize.text import normalize_acronym, strip_index_tags

from .conftest import TAXONOMY, candidate

ICTC_NAME = "2027 8th Information Communication Technologies Conference (ICTC 2027)"


@pytest.mark.parametrize("raw, clean", [
    ("ICTC--SCI", "ICTC"),
    ("MERE--EI", "MERE"),
    ("ICTC--SCI 2027", "ICTC 2027"),
    ("ICTC 2027--SCI", "ICTC 2027"),
    ("ICTC-EI", "ICTC"),
    ("ICTC (EI)", "ICTC"),
    ("ICTC--Scopus", "ICTC"),
    ("ICTC--IEEE", "ICTC"),
    ("ICTC SCI/EI", "ICTC"),
    ("ICTC EI Compendex", "ICTC"),
    ("ICTC Scopus indexed", "ICTC"),
    ("ICECC--ESCI", "ICECC"),
    ("Ei/Scopus-CDIVP", "CDIVP"),
    ("Ei/Scopus/CPCI-ICRPA", "ICRPA"),
])
def test_tags_come_off_an_acronym(raw, clean):
    assert strip_index_tags(raw, "acronym") == clean
    assert normalize_acronym(raw) == normalize_acronym(clean)


@pytest.mark.parametrize("acronym", [
    "SCIS", "EICS", "AgentEvalSci", "Data-Sci", "Cyber-AI", "IEEE ICC", "ACM MM", "IEEE ISI", "SPIE EI",
    "EI", "SCI", "RADAR (IET)", "WI-IAT",
])
def test_acronyms_that_hold_no_tag_stay(acronym):
    assert strip_index_tags(acronym, "acronym") == acronym


def test_legitimate_acronym_parts_normalize_as_before():
    assert normalize_acronym("SCIS 2027") == "SCIS"
    assert normalize_acronym("EICS'27") == "EICS"
    assert normalize_acronym("IEEE ICC 2027") == "ICC"
    assert normalize_acronym("IEEE ISI") == "ISI"
    assert normalize_acronym("EI") == "EI"


@pytest.mark.parametrize("raw, clean", [
    (ICTC_NAME + "--SCI", ICTC_NAME),
    ("2027 5th International Conference on Precision Engineering (PEMM 2027)--ESCI",
     "2027 5th International Conference on Precision Engineering (PEMM 2027)"),
    ("International Conference on Cybersecurity and AI-Based Systems (Scopus)",
     "International Conference on Cybersecurity and AI-Based Systems"),
    ("14th EAI International Wireless Internet Conference (Springer, Scopus, ISI, Ei, more)",
     "14th EAI International Wireless Internet Conference"),
    ("4th EAI International Conference on 6G (Springer, Scopus, Web of Science, Ei Compendex, more)",
     "4th EAI International Conference on 6G"),
    ("Workshop on Data Science - Scopus indexed", "Workshop on Data Science"),
    ("ACM--2027 12th International Conference on Intelligent Information Technology (ICIIT 2027)--ESCI",
     "2027 12th International Conference on Intelligent Information Technology (ICIIT 2027)"),
])
def test_tags_come_off_a_name(raw, clean):
    assert strip_index_tags(raw, "name") == clean


@pytest.mark.parametrize("name", [
    "Conference of the ACM",
    "International Conference on Social Science",
    "IEEE International Conference on Communications",
    "IET International Radar Conference (IET)",
    "International Journal of Computer Networks & Communications - Scopus, ERA Indexed, H Index - 40",
])
def test_names_that_end_in_no_tag_stay(name):
    assert strip_index_tags(name, "name") == name


def test_the_event_s_own_acronym_in_brackets_is_no_tag():
    name = "IS&T International Symposium on Electronic Imaging (EI)"
    assert strip_index_tags(name, "name", keep="EI 2027") == name
    assert strip_index_tags(name, "name") == "IS&T International Symposium on Electronic Imaging"


def test_a_tag_after_the_bracketed_acronym_does_not_hide_it():
    assert split_title(ICTC_NAME + "--SCI") == ("ICTC", "2027 8th Information Communication Technologies Conference")


def test_extract_reads_the_record_without_tags_and_keeps_the_raw_values():
    record = candidate(source="wikicfp", official=False, source_id="200169", acronym="ICTC--SCI", year=2027,
                       name=ICTC_NAME + "--SCI",
                       title="ICTC--SCI 2027 : " + ICTC_NAME + "--SCI")
    assert (record["acronym"], record["acronym_norm"], record["name"]) == ("ICTC", "ICTC", ICTC_NAME)
    assert record["index_tags_removed"] == {"acronym": "ICTC--SCI", "name": ICTC_NAME + "--SCI"}
    assert record["raw"]["title"] == "ICTC--SCI 2027 : " + ICTC_NAME + "--SCI"
    from_title = candidate(source="wikicfp", official=False, source_id="200170", year=2027,
                           title="MERE--EI 2027 : 2027 the 3rd International Conference on Mechanical, "
                                 "Electronic and Robotics Engineering (MERE 2027)--EI")
    assert (from_title["acronym"], from_title["acronym_norm"]) == ("MERE 2027", "MERE")
    assert not from_title["name"].endswith("EI")
    plain = candidate(source="wikicfp", official=False, source_id="1", acronym="SCIS", year=2027,
                      name="Symposium on Cryptography and Information Security")
    assert plain["acronym_norm"] == "SCIS" and plain["index_tags_removed"] == {}


def wikicfp_record(source_id, acronym):
    title = f"{acronym} 2027 : {ICTC_NAME}--SCI"
    return {
        "schema": "cfp.raw/1", "source": "wikicfp", "source_id": source_id,
        "source_url": f"http://www.wikicfp.com/cfp/servlet/event.showcfp?eventid={source_id}",
        "fetched_at": "2026-12-15T20:41:45Z", "acronym": acronym, "name": f"{ICTC_NAME}--SCI", "title": title,
        "year": 2027, "start": "2027-05-21", "end": "2027-05-23", "when": "May 21, 2027 - May 23, 2027",
        "location": "Nanjing, China", "homepage": "http://www.ictc.net/", "kind": None, "city": None,
        "country": None, "parent": None, "proceedings": [], "publisher": None, "sponsors": [],
        "topics": ["networks"], "extra": {"partial": False},
        "milestones": [{"at": "Dec 30, 2026", "label": "Submission Deadline", "previous": [], "status": None,
                        "timezone": None, "track": "main", "type": "submission"}],
    }


def test_tagged_postings_make_one_edition_with_the_plain_id(tmp_path):
    data = tmp_path / "data"
    (data / "raw" / "wikicfp").mkdir(parents=True)
    (data / "overrides").mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    lines = [json.dumps(wikicfp_record("200168", "ICTC")), json.dumps(wikicfp_record("200169", "ICTC--SCI"))]
    (data / "raw" / "wikicfp" / "2026-12-15.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = build.run(tmp_path, generated_at="2026-12-15T00:00:00Z")
    assert [edition["id"] for edition in result["index"]["editions"]] == ["ictc-2027"]
    detail = result["editions"]["ictc-2027"]
    assert (detail["acronym"], detail["series_id"], detail["name"]) == ("ICTC", "ictc", ICTC_NAME)
    assert [source["ref"] for source in detail["sources"]] == ["wikicfp:200168", "wikicfp:200169"]
    assert detail["provenance"]["index_tags_removed"] == [
        {"ref": "wikicfp:200168", "name": ICTC_NAME + "--SCI"},
        {"ref": "wikicfp:200169", "acronym": "ICTC--SCI", "name": ICTC_NAME + "--SCI"},
    ]
