"""Tests for joining series to ranking tables (plan section 4.5)."""

import pytest

from pipeline.normalize.ranking import (is_verdict, latest_rank, load_table, match_series, normalize_rank,
                                        rank_series, title_check)

from pipeline.normalize.text import normalize_acronym

from .conftest import FIXTURES


def rows():
    return load_table(FIXTURES / "raw" / "rankings" / "ICORE2026.csv")


def test_unique_acronym():
    result = match_series("ICASSP", "IEEE International Conference on Acoustics, Speech and Signal Processing", rows())
    assert (result["rank"], result["match"]) == ("B", "exact_acronym")


def test_shared_acronym_picks_closest_title():
    result = match_series("ICCA", "IEEE International Conference on Control and Automation", rows())
    assert (result["rank"], result["match"]) == ("C", "fuzzy_title")


def test_titles_too_close_are_ambiguous():
    result = match_series("SPC", "International Conference on Signal Processing and Communications", rows())
    assert result["match"] in ("fuzzy_title", "ambiguous")
    reordered = match_series(None, "Signal Processing Communications Conference International", rows())
    assert reordered["match"] in ("fuzzy_title", "ambiguous")


def test_generic_title_inside_a_longer_name_is_not_a_match():
    # Without the same acronym, a row whose title is only part of the name
    # must not count. Seen with "AIROSIP" against generic CORE titles.
    name = "International Conference on Artificial Intelligence, Robotics, Signal and Image Processing"
    result = match_series("AIROSIP", name, rows() + [{
        "title": "International Conference on Artificial Intelligence", "acronym": "IC-AI",
        "acronym_norm": "ICAI", "rank": "C", "source": "ICORE2026"}])
    assert result["match"] == "none" and result["rank"] is None


def test_acronym_with_unrelated_title_gives_no_rank():
    result = match_series("WCNC", "Workshop on Clouds and Networked Computing", rows())
    assert result["match"] == "none" and result["rank"] is None
    assert result["rejected"] and result["rejected"][0]["agreement"] == "different"


def test_no_match():
    result = match_series("ZZZ", "Completely Unrelated Meeting", rows())
    assert result["match"] == "none"


def test_override_rank_and_none():
    assert match_series("ZZZ", "x", rows(), override={"rank": "A*"})["rank"] == "A*"
    assert match_series("ICASSP", "x", rows(), override="none")["rank"] is None
    pointed = match_series("ICCA", "x", rows(), override={"title": "International Conference on Computer Applications"})
    assert (pointed["rank"], pointed["match"]) == ("Unranked", "override")


SOURCES = [
    {"id": "ICORE2026", "latest": True},
    {"id": "CORE2023", "latest": True},
    {"id": "CORE2021", "latest": True},
    {"id": "ERA2010", "latest": False},
]


def hit(rank, match="exact_acronym"):
    return {"rank": rank, "match": match, "title": "t", "score": 100, "candidates": []}


def miss(match="none"):
    return {"rank": None, "match": match, "title": None, "score": None, "candidates": []}


@pytest.mark.parametrize("written, canonical", [
    ("a*", "A*"), (" b ", "B"), ("B (needs review)", "B"),
    ("National", "National"), ("National: China", "National"), ("National:China", "National"),
    ("National: korea", "National"), ("National(Spain)", "National"), ("National Russia", "National"),
    ("Nationai: Italian", "National"), ("National/Regional", "National"),
    ("Regional", "Regional"), ("Regional - Baltic", "Regional"), ("Regional:Scandinavia", "Regional"),
    ("Australasian", "Australasian"), ("Australasian B", "Australasian"), ("Australasian C", "Australasian"),
    ("Australasin (missed 2013, changed 2019)", "Australasian"),
    ("Unranked", "Unranked"), ("unranked: merged", "Merged"), ("unranked: not primarily CS", "Unranked"),
    ("NEW", "TBR"), ("Unranked: NEW", "TBR"), ("unranked:NEW", "TBR"), ("TBR", "TBR"),
    ("journal published", "Journal Published"), ("Journal Published", "Journal Published"),
    ("Multiconference", "Multiconference"), ("Multi-conference", "Multiconference"),
    ("A1", "A1"), ("L", "L"),
])
def test_normalize_rank(written, canonical):
    assert normalize_rank(written) == canonical


def test_non_verdict_labels():
    assert not is_verdict(None) and not is_verdict("") and not is_verdict("Multiconference") and not is_verdict("TBR")
    for rank in ("A*", "A", "B", "C", "Unranked", "National", "Regional", "Australasian", "Journal Published"):
        assert is_verdict(rank)


def test_latest_rank_takes_newest_verdict():
    per_table = {"ICORE2026": hit("A"), "CORE2023": hit("B"), "CORE2021": hit("C")}
    assert latest_rank(per_table, SOURCES) == {"source": "ICORE2026", "rank": "A", "match": "exact_acronym"}


@pytest.mark.parametrize("label", ["Multiconference", "TBR"])
def test_latest_rank_skips_label_that_is_not_a_verdict(label):
    # ICASSP is "Multiconference" in ICORE 2026 and "B" in CORE 2023.
    per_table = {"ICORE2026": hit(label), "CORE2023": hit("B", "fuzzy_title"), "CORE2021": hit("A")}
    assert latest_rank(per_table, SOURCES) == {"source": "CORE2023", "rank": "B", "match": "fuzzy_title"}


def test_latest_rank_skips_unmatched_and_non_verdict_tables():
    per_table = {"ICORE2026": hit("TBR"), "CORE2023": miss("ambiguous"), "CORE2021": hit("National")}
    assert latest_rank(per_table, SOURCES) == {"source": "CORE2021", "rank": "National", "match": "exact_acronym"}


def test_latest_rank_unranked_and_national_are_verdicts():
    assert latest_rank({"ICORE2026": hit("Unranked"), "CORE2023": hit("A")}, SOURCES)["rank"] == "Unranked"
    assert latest_rank({"ICORE2026": hit("National"), "CORE2023": hit("A")}, SOURCES)["rank"] == "National"


def test_latest_rank_falls_back_to_first_match_without_verdict():
    per_table = {"ICORE2026": miss(), "CORE2023": hit("Multiconference"), "CORE2021": hit("TBR")}
    assert latest_rank(per_table, SOURCES) == {"source": "CORE2023", "rank": "Multiconference",
                                               "match": "exact_acronym"}


def test_latest_rank_ignores_tables_not_marked_latest():
    per_table = {"ICORE2026": hit("Multiconference"), "ERA2010": hit("A")}
    assert latest_rank(per_table, SOURCES)["source"] == "ICORE2026"


def test_latest_rank_without_match():
    per_table = {"ICORE2026": miss(), "CORE2023": miss("ambiguous")}
    assert latest_rank(per_table, SOURCES) == {"source": "ICORE2026", "rank": None, "match": "ambiguous"}
    assert latest_rank({}, SOURCES) is None


def test_merged_is_not_a_verdict():
    assert not is_verdict("Merged")


ICSE_ROW = {"title": "International Conference on Software Engineering", "acronym": "ICSE",
            "acronym_norm": "ICSE", "rank": "A*", "for_codes": []}
OTHER_ICSE = "2026 3rd International Conference on Intelligent Communication, Sensing and Electromagnetics"


def test_series_sharing_an_acronym_needs_a_matching_title():
    """The lone ICSE row is not the rank of another ICSE that kept a hashed id."""
    lax = match_series("ICSE", OTHER_ICSE, [ICSE_ROW])
    assert lax["rank"] is None  # generic words alone never confirm a title
    strict = match_series("ICSE", OTHER_ICSE, [ICSE_ROW], strict=True)
    assert strict["rank"] is None and strict["match"] == "none"
    series = [{"id": "icse", "acronym_norm": "ICSE", "name": ICSE_ROW["title"]},
              {"id": "icse-0c1f", "acronym_norm": "ICSE", "name": OTHER_ICSE}]
    ranks = rank_series(series, {"ICORE2026": [ICSE_ROW]}, [{"id": "ICORE2026", "latest": True}], {})
    assert ranks["icse"]["ICORE2026"]["rank"] == "A*"
    assert ranks["icse-0c1f"]["ICORE2026"]["rank"] is None


def test_renamed_series_is_found_by_an_older_name():
    row = {"title": "International World Wide Web Conference", "acronym": "WWW", "acronym_norm": "WWW",
           "rank": "A*", "for_codes": []}
    other = {"title": "Workshop on Wonderful Widgets", "acronym": "WWW", "acronym_norm": "WWW",
             "rank": "C", "for_codes": []}
    series = [{"id": "www", "acronym_norm": "WWW", "name": "The Web Conference",
               "names": ["The Web Conference", "International World Wide Web Conferences"]}]
    ranks = rank_series(series, {"ICORE2026": [row, other]}, [{"id": "ICORE2026", "latest": True}], {})
    assert (ranks["www"]["ICORE2026"]["rank"], ranks["www"]["ICORE2026"]["title"]) == ("A*", row["title"])


def row(title, acronym, rank="C"):
    """One ranking-table row."""
    return {"title": title, "acronym": acronym, "acronym_norm": normalize_acronym(acronym), "rank": rank,
            "for_codes": []}


TRUSTED_ATC = row("International Conference on Advanced and Trusted Computing "
                  "(was International Conference on Autonomic and Trusted Computing)", "ATC")


def test_atc_communications_conference_is_not_trusted_computing():
    """The acronym ATC alone does not give the communications conference the C of trusted computing."""
    result = match_series("ATC", "International Conference on Advanced Technologies for Communications (ATC)",
                          [TRUSTED_ATC])
    assert result["match"] == "none" and result["rank"] is None
    assert [item["title"] for item in result["rejected"]] == [TRUSTED_ATC["title"]]
    assert result["rejected"][0]["agreement"] == "different"


@pytest.mark.parametrize("name", [
    "International Conference on Advanced and Trusted Computing",
    "IEEE International Conference on Autonomic and Trusted Computing",  # the former name in brackets
])
def test_atc_trusted_computing_keeps_its_rank(name):
    assert match_series("ATC", name, [TRUSTED_ATC])["rank"] == "C"


@pytest.mark.parametrize("acronym, name, title, row_acronym, rank", [
    # Renamed series whose table keeps the old name.
    ("AAAI", "The Forty-First AAAI Conference on Artificial Intelligence",
     "National Conference of the American Association for Artificial Intelligence", "AAAI", "A*"),
    ("SIGCSE", "Technical Symposium on Computer Science Education Conference",
     "ACM Special Interest Group on Computer Science Education Conference", "SIGCSE", "A"),
    ("CCGRID", "IEEE International Symposium on Cluster, Cloud and Internet Computing",
     "IEEE International Symposium on Cluster, Cloud and Grid Computing", "CCGRID", "B"),
    ("IEA/AIE", "The 40th International Conference on Industrial, Engineering & Other Applications of "
     "Applied Intelligent Systems", "International Conference on Industrial and Engineering Applications of "
     "Artificial Intelligence and Expert Systems", "IEA/AIE", "C"),
    ("NeurIPS", "The Fortieth Annual Conference on Neural Information Processing Systems",
     "Advances in Neural Information Processing Systems (was NIPS)", "NeurIPS", "A*"),
    ("ICSOFT", "22nd International Conference on Software Technologies",
     "International Conference on Software and Data Technologies", "ICSOFT", "C"),
    # A table title that is only the acronym.
    ("EuroSys", "European Conference on Computer Systems", "Eurosys Conference", "EuroSys", "A"),
    # Another acronym in the table, spelled by the same title.
    ("AJCAI", "Australasian Joint Conference on Artificial Intelligence 2027",
     "Australasian Joint Conference on Artificial Intelligence", "AI", "B"),
])
def test_renamed_and_respelled_series_keep_their_rank(acronym, name, title, row_acronym, rank):
    result = match_series(normalize_acronym(acronym), name, [row(title, row_acronym, rank)])
    assert result["rank"] == rank, result


@pytest.mark.parametrize("acronym, name, title", [
    ("ICCC", "2026 the 12th International Conference on Computer and Communications",
     "International Conference on Computational Creativity"),
    ("ITC", "International Test Conference", "International Teletraffic Congress"),
    ("WISA", "Web Information Systems and Applications",
     "International Workshop on Information Security Applications"),
    ("SAS", "2027 IEEE Sensors Applications Symposium (SAS)", "Static Analysis Symposium"),
    ("ICISS", "2027 The 10th International Conference on Information Science and Systems",
     "International Conference on Information Systems Security"),
])
def test_shared_acronym_with_another_event_gives_no_rank(acronym, name, title):
    result = match_series(normalize_acronym(acronym), name, [row(title, acronym)])
    assert result["match"] == "none" and result["rank"] is None


GENERIC_AI = row("International Conference on Artificial Intelligence", "IC-AI")
ICITA = row("International Conference on Information Technology and Applications", "ICITA")


@pytest.mark.parametrize("acronym, name", [
    # Another acronym and a title with only field words: CAAI's CICAI is not
    # the generic "International Conference on Artificial Intelligence".
    ("CICAI", "CAAI International Conference on Artificial Intelligence"),
    # A congress is not a conference with a longer acronym.
    ("ITA", "International Congress on Information, Technology and Applications"),
    # No acronym to back a generic title.
    ("", "International Conference on Artificial Intelligence"),
])
def test_generic_title_or_other_event_type_gives_no_rank(acronym, name):
    result = match_series(normalize_acronym(acronym), name, [GENERIC_AI, ICITA])
    assert result["rank"] is None, result
    assert result["rejected"] and result["rejected"][0]["reason"]


@pytest.mark.parametrize("acronym, name, table_row", [
    # The same acronym still backs a generic title.
    ("ICAI", "The 2027 International Conference on Artificial Intelligence", GENERIC_AI),
    ("ICITA", "21st International Conference on Information Technology and Applications", ICITA),
])
def test_generic_title_with_the_same_acronym_keeps_its_rank(acronym, name, table_row):
    assert match_series(normalize_acronym(acronym), name, [table_row])["rank"] == "C"


def test_event_type_counts_only_when_acronyms_differ():
    symposium = row("International Symposium on Code Generation and Optimization", "CGO")
    congress = "International Congress on Code Generation and Optimization"
    assert title_check(normalize_acronym("IEEE/ACM CGO"), congress, symposium)["ok"]
    check = title_check(normalize_acronym("ICGO"), congress, symposium)
    assert not check["ok"] and "kinds of event" in check["reason"]


def test_table_index_follows_a_changed_table():
    table = [row("International Conference on Software Engineering", "ICSE", "A*")]
    assert match_series("ICSE", "International Conference on Software Engineering", table)["rank"] == "A*"
    table.append(row("International Symposium on Software Testing and Analysis", "ISSTA", "A"))
    assert match_series("ISSTA", "International Symposium on Software Testing and Analysis", table)["rank"] == "A"
    assert match_series("", "International Symposium on Software Testing and Analysis", table)["rank"] == "A"
