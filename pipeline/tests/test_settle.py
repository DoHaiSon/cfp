"""Tests for the cases settled in code instead of the review queue."""

from pipeline.normalize import build, dedupe, settle
from pipeline.normalize.ranking import match_series, rank_series
from pipeline.normalize.text import normalize_acronym

from .conftest import candidate


def row(title, acronym, rank):
    return {"title": title, "acronym": acronym, "acronym_norm": normalize_acronym(acronym), "rank": rank,
            "for_codes": []}


# --- possible duplicates -------------------------------------------------

def test_events_on_one_organiser_site_are_two_events():
    computing = candidate(source="ccfddl", official=False, source_id="computing27", acronym="Computing", year=2027,
                          name="Computing Conference (SAI)", homepage="https://saiconference.com/Computing")
    vision = candidate(source="official", source_id="cvc-2027", acronym="CVC", year=2027,
                       name="Computer Vision Conference", homepage="https://saiconference.com/Computing")
    shared = dedupe.signals(computing, vision)
    assert shared == ["host"]
    assert dedupe.one_signal_verdict(computing, vision, shared) == "different"
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([computing, vision]))
    assert len(clusters) == 2 and possible == []


def test_same_site_without_names_or_acronyms_stays_reported():
    left = {"name": "https://example.org/conf", "acronym_norm": ""}
    right = {"name": "International Conference on Examples", "acronym_norm": ""}
    assert settle.one_signal(left, right, ["host"], True) is None


def test_same_site_with_different_acronyms_and_a_url_name_is_two_events():
    left = {"name": "https://saiconference.com/IntelliSys", "acronym_norm": "INTELLISYS"}
    right = {"name": "Computer Vision Conference", "acronym_norm": "CVC"}
    assert settle.one_signal(left, right, ["host"], False) == "different"


def test_challenge_at_a_conference_is_another_event():
    main = candidate(source="aideadlines", official=False, source_id="miccai26", acronym="MICCAI", year=2026,
                     name="International Conference on Medical Image Computing and Computer-Assisted Intervention")
    challenge = candidate(source="openreview", official=False, source_id="MICCAI.org/2026/Challenge/SynthOCT",
                          acronym="MICCAI", year=2026, name="SynthOCT Challenge 2026")
    shared = dedupe.signals(main, challenge)
    assert shared == ["acronym_year"]
    assert dedupe.one_signal_verdict(main, challenge, shared) == "different"
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([main, challenge]))
    assert len(clusters) == 2 and possible == []


def test_two_workshops_at_one_conference_are_two_events():
    left = {"name": "International FrameNet Workshop 2027", "acronym_norm": "EACL"}
    right = {"name": "EACL 2027 Student Research Workshop", "acronym_norm": "EACL"}
    assert settle.one_signal(left, right, ["acronym_year"], True) == "different"


def test_two_conference_names_under_one_acronym_stay_reported():
    left = {"name": "International Conference on Aerospace, Aerodynamics and Mechatronics Engineering",
            "acronym_norm": "AAME"}
    right = {"name": "2027 the 10th International Conference on Aeronautical, Aerospace and Mechanical Engineering",
             "acronym_norm": "AAME"}
    assert settle.one_signal(left, right, ["acronym_year"], True) is None


def test_series_called_workshop_and_conference_stays_reported():
    left = {"name": "International Workshop on Modeling Analysis and Simulation of Wireless and Mobile Systems",
            "acronym_norm": "MSWIM"}
    right = {"name": "ACM International Conference on Modeling Analysis and Simulation of Wireless and Mobile "
                     "Systems", "acronym_norm": "MSWIM"}
    assert settle.one_signal(left, right, ["acronym_year"], True) is None


# --- ranking rows that tie ------------------------------------------------

def test_one_row_listed_twice_is_joined():
    rows = [row("Artificial Intelligence in Education", "AIED", "44"),
            row("Artificial Intelligence in Education", "AIED", "44")]
    result = match_series("AIED", "International Conference on Artificial Intelligence in Education", rows)
    assert (result["rank"], result["match"]) == ("44", "fuzzy_title")


def test_field_ratings_of_one_event_keep_the_highest():
    rows = [row("Conference on Decision and Control", "CDC", "84"),
            row("Conference on Decision and Control", "CDC", "30")]
    result = match_series("CDC", "IEEE Conference on Decision and Control", rows)
    assert result["rank"] == "84"


def test_field_ratings_under_two_spellings_keep_the_highest():
    rows = [row("Computer Vision Theory and Applications", "VISAPP", "10"),
            row("International Conference on Computer Vision Theory and Applications", "VISAPP", "0")]
    result = match_series("VISAPP", "International Conference on Computer Vision Theory and Applications", rows)
    assert (result["rank"], result.get("tie_break")) == ("10", "highest_field_rating")


def test_two_letter_grades_under_one_title_stay_ambiguous():
    rows = [row("International Conference on Testing", "ICT", "A"),
            row("International Conference on Testing", "ICT", "B")]
    result = match_series("ICT", "International Conference on Testing", rows)
    assert result["match"] == "ambiguous"


def test_rows_with_the_same_grade_under_other_acronyms_are_joined():
    rows = [row("Australasian Joint Conference on Artificial Intelligence", "AI", "Australasian"),
            row("Australian Joint Conference on Artificial Intelligence", "AusAI", "Australasian")]
    ranks = rank_series([{"id": "ajcai", "acronym_norm": "AJCAI",
                          "name": "Australasian Joint Conference on Artificial Intelligence"}],
                        {"CORE2018": rows}, [{"id": "CORE2018"}], {})
    result = ranks["ajcai"]["CORE2018"]
    assert (result["rank"], result["match"]) == ("Australasian", "fuzzy_title")
    assert result["title"] == "Australasian Joint Conference on Artificial Intelligence"


def test_closest_full_name_breaks_a_tie_between_grades():
    tied = [(95, row("International Conference on Signal Processing", "SPC", "B"), {"status": "same"}),
            (94, row("International Conference on Signal Processing and Communications", "SPC", "C"),
             {"status": "same"})]
    settled = settle.break_tie("International Conference on Signal Processing and Communications", "SPC", tied)
    assert settled[1]["rank"] == "C" and settled[3] == "closest_full_name"


def test_close_full_names_with_different_grades_stay_ambiguous():
    tied = [(95, row("Conference on Signal Processing Systems", "SPS", "B"), {"status": "same"}),
            (94, row("Conference on Signal Processing System", "SPS", "C"), {"status": "same"})]
    assert settle.break_tie("Conference on Signal Processing Systems 2027", "SPS", tied) is None


# --- publishers -----------------------------------------------------------

def test_every_named_publisher_is_kept_in_order():
    ase = candidate(source="official", source_id="ase-2027", acronym="ASE", year=2027,
                    name="IEEE/ACM International Conference on Automated Software Engineering")
    publisher = build.resolve_publisher([ase], ase["name"], None)
    assert publisher == {"value": "IEEE/ACM", "status": "resolved", "method": "keyword_rule"}
    hri = candidate(source="official", source_id="hri-2027", acronym="HRI", year=2027,
                    name="ACM/IEEE International Conference on Human-Robot Interaction")
    assert build.resolve_publisher([hri], hri["name"], None)["value"] == "ACM/IEEE"


def test_one_publisher_is_unchanged():
    icassp = candidate(source="official", source_id="icassp-2027", acronym="ICASSP", year=2027,
                       name="IEEE International Conference on Acoustics, Speech and Signal Processing")
    assert build.resolve_publisher([icassp], icassp["name"], None)["value"] == "IEEE"


# --- ICORE join metric ----------------------------------------------------

def test_a_row_for_another_event_does_not_list_the_series():
    rows = [row("International Conference on Advanced and Trusted Computing", "ATC", "C")]
    result = match_series("ATC", "International Conference on Advanced Technologies for Communications", rows)
    assert result["match"] == "none"
    assert settle.listed_in(result) is False


def test_joined_and_ambiguous_results_list_the_series():
    assert settle.listed_in({"match": "exact_acronym"})
    assert settle.listed_in({"match": "ambiguous"})
    assert settle.listed_in({"match": "none", "rejected": [{"agreement": "acronym_only"}]})
