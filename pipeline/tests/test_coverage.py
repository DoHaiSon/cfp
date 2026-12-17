"""Tests of the series coverage check and of the official reader of missing series."""

import re
from datetime import date

import yaml

from pipeline import coverage
from pipeline.adapters import official_pages
from pipeline.tests.conftest import REPO

SOCIAL = REPO / "pipeline" / "adapters" / "config" / "social_series.yaml"

TODAY = date(2026, 12, 15)


def edition(id_, acronym, name, start=None, end=None, year=None):
    year = year or int(id_.rsplit("-", 1)[-1])
    return {"id": id_, "acronym": acronym, "series_id": id_.rsplit("-", 1)[0], "name": name,
            "start": start, "end": end, "year": year}


def test_norm_joins_spellings():
    assert coverage.norm("USENIX-Security") == coverage.norm("USENIX Security") == "usenixsecurity"
    assert coverage.norm("S&P") == "sp"


def test_status_covered_past_and_missing():
    editions = [
        edition("neurips-2026", "NeurIPS", "Conference on Neural Information Processing Systems", "2026-12-06", "2026-12-12"),
        edition("icml-2027", "ICML", "International Conference on Machine Learning", "2027-07-10", "2027-07-16"),
        edition("hotos-2024", "HotOS", "Workshop on Hot Topics in Operating Systems", "2024-05-01", "2024-05-02"),
    ]
    index = coverage.edition_index(editions)
    neurips = {"keys": ["neurips"], "name": "Neural Information Processing Systems"}
    aaai = {"keys": ["aaai"], "name": "AAAI Conference on Artificial Intelligence"}
    icml = {"keys": ["icml"], "name": "International Conference on Machine Learning"}
    hotos = {"keys": ["hotos"], "name": "Workshop on Hot Topics in Operating Systems"}
    assert coverage.series_status(icml, index, TODAY)["status"] == "covered"
    assert coverage.series_status(neurips, index, TODAY)["status"] == "between"
    assert coverage.series_status(hotos, index, TODAY)["status"] == "stale"
    assert coverage.series_status(aaai, index, TODAY)["status"] == "missing"


def test_same_acronym_other_event_is_flagged():
    index = coverage.edition_index([edition("ccs-2027", "CCS", "International Conference on Cloud Computing Services", "2027-03-01", "2027-03-02")])
    result = coverage.series_status({"keys": ["ccs"], "name": "ACM Conference on Computer and Communications Security"}, index, TODAY)
    assert result["name_mismatch"] and result["status"] == "covered"


def test_ranked_takes_the_newest_letter(tmp_path):
    (tmp_path / "ICORE2026.csv").write_text(
        '1,"IEEE International Conference on Acoustics, Speech and Signal Processing",ICASSP,ICORE2026,Multiconference,Yes,4603,,\n'
        "2,Conference on Neural Information Processing Systems,NeurIPS,ICORE2026,A*,Yes,4611,,\n"
        "3,Some Workshop,SW,ICORE2026,C,Yes,4602,,\n"
        "4,Regional Conference,RC,ICORE2026,National: China,Yes,4602,,\n", encoding="utf-8")
    (tmp_path / "CORE2023.csv").write_text(
        '1,"IEEE International Conference on Acoustics, Speech and Signal Processing",ICASSP,CORE2023,A,Yes,4603,,\n'
        "9,Dropped Conference,DC,CORE2023,A*,Yes,4602,,\n"
        "4,Regional Conference,RC,CORE2023,A,Yes,4602,,\n", encoding="utf-8")
    (tmp_path / "MSAR2014.csv").write_text("1,Other,SW,MSAR2014,A*,Yes,4602,,\n", encoding="utf-8")
    ranked = coverage.load_ranked(tmp_path)
    assert ranked["neurips"]["rank"] == "A*" and ranked["neurips"]["field"] == "machine-learning"
    assert ranked["icassp"]["rank"] == "A" and ranked["icassp"]["table"] == "CORE2023"
    assert ranked["icassp"]["field"] == coverage.FOR_FIELDS["4603"]
    # National is a verdict, a non-CORE table is not read, a dropped series stays out.
    assert "sw" not in ranked and "dc" not in ranked and "rc" not in ranked


def test_reference_list_is_well_formed():
    entries = coverage.load_hand_list()
    assert len(entries) >= 150
    acronyms = [coverage.norm(entry["acronym"]) for entry in entries]
    assert len(acronyms) == len(set(acronyms))
    for entry in entries:
        assert entry["field"] in coverage.FIELDS, entry["acronym"]
        assert entry["kind"] in ("conference", "workshop"), entry["acronym"]
        for key in ("homepage", "url_template", "edition_url"):
            if entry.get(key):
                assert entry[key].startswith("https://"), entry["acronym"]
        if entry.get("url_template"):
            assert "{year}" in entry["url_template"] or "{yy}" in entry["url_template"], entry["acronym"]
        # Nothing pinned to one year: it would point at a past edition next year.
        assert not entry.get("edition_url"), entry["acronym"]
        fixed = (entry.get("homepage") or "") + (entry.get("url_template") or "").replace("{year}", "").replace("{yy}", "")
        assert not re.search(r"(?<!\d)20[2-3]\d(?!\d)", fixed), entry["acronym"]
        for alias in entry.get("aliases") or []:
            assert not re.search(r"(?<!\d)20[2-3]\d(?!\d)", alias), entry["acronym"]


def test_run_writes_the_report(tmp_path):
    (tmp_path / "data" / "public" / "editions").mkdir(parents=True)
    (tmp_path / "data" / "raw" / "rankings").mkdir(parents=True)
    result = coverage.run(tmp_path, TODAY)
    assert result["share"] == 0.0
    assert (tmp_path / "data" / "review" / "series_coverage.md").exists()
    assert "| **All** |" in result["markdown"]


def test_official_reads_only_missing_reference_series():
    reference = [
        {"acronym": "NDSS", "name": "Network and Distributed System Security Symposium",
         "url_template": "https://www.ndss-symposium.org/ndss{year}/"},
        {"acronym": "WOOT", "name": "USENIX WOOT Conference on Offensive Technologies",
         "url_template": "https://www.usenix.org/conference/woot{yy}"},
        {"acronym": "RAID", "name": "Research in Attacks, Intrusions and Defenses"},
        {"acronym": "S&P", "name": "IEEE Symposium on Security and Privacy", "aliases": ["SP"],
         "homepage": "https://sp.example.org/"},
    ]
    editions = [edition("ndss-2027", "NDSS", "Network and Distributed System Security Symposium", "2027-03-22", "2027-03-26"),
                edition("sp-2026", "SP", "IEEE Symposium on Security and Privacy", "2026-05-18", "2026-05-21")]
    targets = official_pages.reference_targets(reference, editions, TODAY)
    assert [(t["series"]["acronym"], t["url"], t["years"]) for t in targets] == [
        ("WOOT", "https://www.usenix.org/conference/woot27", [2027]),
        ("S&P", "https://sp.example.org/", [2027]),
    ]
    assert targets[0]["series"]["country"] is None


def test_fill_year():
    assert official_pages.fill_year("https://a.org/x{year}/y{yy}", 2027) == "https://a.org/x2027/y27"


def test_reference_file_path_is_in_the_repo():
    assert official_pages.REFERENCE_FILE == REPO / "pipeline" / "adapters" / "config" / "reference_series.yaml"


def test_series_that_ended_are_left_out():
    hand = [{"acronym": "USENIX", "name": "USENIX Annual Technical Conference", "field": "systems",
             "aliases": ["USENIX ATC"], "ended": 2025, "homepage": "https://www.usenix.org/"}]
    ranked = {"usenix": {"acronym": "USENIX", "name": "USENIX Annual Technical Conference", "field": "systems",
                         "rank": "A", "table": "ICORE2026"}}
    assert coverage.build_reference(hand, ranked) == []
    assert official_pages.reference_targets(hand, [], date(2026, 12, 15)) == []


def test_social_series_file():
    import re as _re
    social = yaml.safe_load(SOCIAL.read_text(encoding="utf-8"))
    computing = yaml.safe_load((REPO / "pipeline" / "adapters" / "config" / "reference_series.yaml").read_text(encoding="utf-8"))
    slug = lambda text: _re.sub(r"[^a-z0-9]", "", text.lower())  # noqa: E731
    slugs = [slug(entry["acronym"]) for entry in social]
    assert len(slugs) == len(set(slugs)), "two social series share a slug"
    assert not set(slugs) & {slug(entry["acronym"]) for entry in computing}
    for entry in social:
        assert entry["field"] in coverage.FIELDS, entry["acronym"]
        assert entry.get("homepage") or entry.get("url_template"), entry["acronym"]
        address = entry.get("homepage") or entry["url_template"]
        assert address.startswith("https://"), entry["acronym"]
        # A series page, never the page of one edition: no year in the address.
        assert not _re.search(r"20\d\d", address), entry["acronym"]
        assert entry.get("topics"), entry["acronym"]
    assert len(coverage.load_hand_list()) == len(social) + len(computing)


def test_social_series_topic_labels_are_mapped():
    social = yaml.safe_load(SOCIAL.read_text(encoding="utf-8"))
    mapping = yaml.safe_load((REPO / "data" / "taxonomy" / "source_topic_map.yaml").read_text(encoding="utf-8"))
    topics = {item["id"] for item in yaml.safe_load((REPO / "data" / "taxonomy" / "topics.yaml").read_text(encoding="utf-8"))}
    for entry in social:
        for label in entry["topics"]:
            assert label in mapping, label
            assert set(mapping[label]) <= topics, label
