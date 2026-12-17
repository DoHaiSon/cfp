"""Tests for topic assignment (plan section 4.4)."""

import pytest

from pipeline.normalize.topics import assign_topics


def test_keyword_rule(taxonomy):
    result = assign_topics("International Conference on Signal Processing and Communications", [], taxonomy)
    assert result["method"] == "keyword_rule"
    assert "signal-processing" in result["value"]


def test_source_topic_first(taxonomy):
    result = assign_topics("Some Symposium", ["Machine Learning"], taxonomy)
    assert result["method"] == "source_topic" and result["value"] == ["machine-learning"]


def test_unmapped_source_topic_is_reported(taxonomy):
    # A label that no keyword reads ("Edge AI magic" is now read as AI).
    result = assign_topics("Some Symposium", ["Zorblax magic"], taxonomy)
    assert result["unmapped"] == ["Zorblax magic"]


def test_inherited_from_previous_year(taxonomy):
    result = assign_topics("TritonNext Symposium", [], taxonomy, previous=["machine-learning"])
    assert result["method"] == "inherited" and result["value"] == ["machine-learning"]


def test_override(taxonomy):
    result = assign_topics("Anything", [], taxonomy, override=["security"])
    assert result["method"] == "override" and result["value"] == ["security"]


def test_unknown(taxonomy):
    result = assign_topics("Intergalactic workshop of stamp collectors", [], taxonomy)
    assert result["status"] == "unknown" and result["value"] == []


def test_neural_network_is_not_networking(taxonomy):
    result = assign_topics("Workshop on Neural Networks", [], taxonomy)
    assert "networking" not in result["value"]


ICASSP = "IEEE International Conference on Acoustics, Speech, and Signal Processing"


def test_coarse_ccf_graphics_category_follows_the_name(taxonomy):
    # ccfddl files ICASSP under CCF "CG" (graphics and multimedia).
    result = assign_topics(ICASSP, ["Graphics"], taxonomy)
    assert result["method"] == "source_topic"
    assert "graphics" not in result["value"]
    assert {"speech", "signal-processing"} <= set(result["value"])


def test_coarse_category_falls_back_when_the_name_names_nothing(taxonomy):
    result = assign_topics("ACM SIGGRAPH Asia", ["Graphics"], taxonomy)
    assert result["value"] == ["graphics", "multimedia"]


def test_plain_source_label_is_always_assigned(taxonomy):
    result = assign_topics("IEEE Conference on Computer Communications", ["Network System"], taxonomy)
    assert result["value"] == ["communications", "networking"]


@pytest.mark.parametrize("codes", [["4006"], ["0906"], ["1005"]])
def test_ranking_for_beats_a_wrong_source_category(taxonomy, codes):
    result = assign_topics(ICASSP, ["Graphics", "Computer Graphics"], taxonomy, for_codes=codes)
    assert result["method"] == "ranking_for"
    assert "signal-processing" in result["value"]
    assert "graphics" not in result["value"] and "multimedia" not in result["value"]


def test_ranking_for_multimedia_code_keeps_speech_and_signal_processing(taxonomy):
    # ICORE2026 and CORE2023 give ICASSP 4603 (computer vision and multimedia computation).
    result = assign_topics(ICASSP, ["Graphics"], taxonomy, for_codes=["4603"])
    assert result == {"value": ["speech", "signal-processing"], "status": "resolved", "method": "ranking_for",
                      "reason": None, "unmapped": [], "fallback": False}


def test_ranking_for_fallback_when_the_name_names_nothing(taxonomy):
    result = assign_topics("Symposium on Networking Research", [], taxonomy, for_codes=["4006"])
    assert result["value"] == ["networking"]
    result = assign_topics("European Conference on Something", [], taxonomy, for_codes=["4006"])
    assert result["method"] == "ranking_for" and result["value"] == ["communications"]


def test_ranking_for_secondary_code_gives_no_fallback(taxonomy):
    # SIGGRAPH: 4607, 4603, 4608. Only the primary code's fallback may apply.
    name = "ACM SIG International Conference on Computer Graphics and Interactive Techniques"
    assert assign_topics(name, [], taxonomy, for_codes=["4607", "4603", "4608"])["value"] == ["graphics"]
    assert assign_topics("Annual Gathering", [], taxonomy, for_codes=["4607", "4603", "4608"])["value"] == ["graphics"]


def test_ranking_for_keeps_cross_cutting_topics(taxonomy):
    # MICCAI: 4601 (applied computing), 4603.
    result = assign_topics("Medical Image Computing and Computer-Assisted Intervention", [], taxonomy,
                           for_codes=["4601", "4603"])
    assert result["value"] == ["computer-vision", "health"]


def test_ranking_for_two_digit_and_unknown_codes(taxonomy):
    # 4699 is not in the map; its division 46 allows every topic but has no fallback.
    result = assign_topics("International Conference on Software Testing", [], taxonomy, for_codes=["4699"])
    assert result["method"] == "ranking_for" and result["value"] == ["software-engineering"]
    result = assign_topics("Intergalactic workshop of stamp collectors", [], taxonomy, for_codes=["46", "XYZ"])
    assert result["method"] == "none"
    result = assign_topics("Some Symposium", ["Machine Learning"], taxonomy, for_codes=["9999"])
    assert result["method"] == "source_topic"


def test_override_beats_ranking_for(taxonomy):
    result = assign_topics(ICASSP, [], taxonomy, override=["speech"], for_codes=["4603"])
    assert result["method"] == "override" and result["value"] == ["speech"]


def test_ranking_codes_uses_the_existing_match():
    from pipeline.normalize.topics import ranking_codes
    tables = {
        "ICORE2026": [{"title": "Acoustics Conf", "acronym_norm": "ICASSP", "rank": "B", "for_codes": ["4603"]}],
        "CORE2023": [{"title": "Acoustics Conf", "acronym_norm": "ICASSP", "rank": "B", "for_codes": ["4006"]}],
        "CORE2008": [{"title": "Acoustics Conf", "acronym_norm": "ICASSP", "rank": "B", "for_codes": []}],
    }
    sources = [{"id": "CORE2008", "year": 2008}, {"id": "CORE2023", "year": 2023}, {"id": "ICORE2026", "year": 2026}]
    matched = {"match": "exact_acronym", "title": "Acoustics Conf"}
    per_table = {"ICORE2026": matched, "CORE2023": matched, "CORE2008": matched}
    assert ranking_codes(per_table, tables, sources, "ICASSP") == {"source": "ICORE2026", "codes": ["4603"]}
    per_table["ICORE2026"] = {"match": "ambiguous", "title": None}
    assert ranking_codes(per_table, tables, sources, "ICASSP") == {"source": "CORE2023", "codes": ["4006"]}
    assert ranking_codes({"CORE2008": matched}, tables, sources, "ICASSP") is None


def test_ranking_for_is_skipped_when_the_codes_disagree_with_the_name(taxonomy):
    # An ISIP row filed under 0806 (information systems) is another series than
    # "Intelligent Signal and Image Processing": the name decides as before.
    name = "International Conference on Intelligent Signal and Image Processing"
    result = assign_topics(name, [], taxonomy, for_codes=["0806"])
    assert result["method"] == "keyword_rule" and "image-processing" in result["value"]


def test_ranking_for_does_not_leak_between_editions(taxonomy):
    # Cross-cutting topics of one edition must not stick to a code's fallback.
    assert assign_topics("Medical Computing Days", [], taxonomy, for_codes=["4608"])["value"] == ["hci", "health"]
    assert assign_topics("Annual Gathering", [], taxonomy, for_codes=["4608"])["value"] == ["hci"]


# Fallbacks for editions that no stronger signal gives a topic.

def test_fallback_keyword_when_nothing_else(taxonomy):
    result = assign_topics("Workshop on Corpora and Grammar 36", [], taxonomy)
    assert result["method"] == "keyword_rule" and result["value"] == ["nlp"] and result["fallback"]


def test_linguistics_is_its_own_topic_but_computational_linguistics_is_nlp(taxonomy):
    result = assign_topics("Formal Approaches to Slavic Linguistics 36", [], taxonomy)
    assert result["method"] == "keyword_rule" and result["value"] == ["linguistics"] and not result["fallback"]
    result = assign_topics("Annual Meeting of the Association for Computational Linguistics", [], taxonomy)
    assert "linguistics" not in result["value"] and "nlp" in result["value"]


def test_social_science_topics(taxonomy):
    cases = {
        "ASSA Annual Meeting (Allied Social Science Associations, American Economic Association)": "economics",
        "Academy of Management Annual Meeting": "management",
        "International Communication Association Annual Conference": "media-communication",
        "American Political Science Association Annual Meeting": "political-science",
        "American Historical Association Annual Meeting": "humanities",
    }
    for name, topic in cases.items():
        assert topic in assign_topics(name, [], taxonomy)["value"], name
    # Telecommunications stays apart from communication studies.
    result = assign_topics("International Communication Association Annual Conference", [], taxonomy)
    assert "communications" not in result["value"]
    result = assign_topics("IEEE International Conference on Communications", [], taxonomy)
    assert "communications" in result["value"] and "media-communication" not in result["value"]
    # Society names and network management are not sociology or management.
    for name in ("IEEE Computer Society Annual Symposium on VLSI", "Network Operations and Management Symposium",
                 "Financial Cryptography and Data Security", "Cognitive Radio Oriented Wireless Networks"):
        value = assign_topics(name, [], taxonomy)["value"]
        assert not {"sociology", "management", "finance-accounting", "psychology"} & set(value), (name, value)


def test_fallback_keyword_does_not_change_a_strong_result(taxonomy):
    # "language models" is a fallback keyword of nlp; the name already names security.
    result = assign_topics("Workshop on Security of Language Models", [], taxonomy)
    assert result["value"] == ["security"] and not result["fallback"]
    result = assign_topics("Workshop on Language Models", ["Machine Learning"], taxonomy)
    assert result["method"] == "source_topic" and result["value"] == ["machine-learning"]


def test_fallback_keywords_are_whole_words(taxonomy):
    # "ml" must not match inside "html" and "image" not inside "imagery".
    result = assign_topics("Symposium on HTML Imagery", [], taxonomy)
    assert result["value"] == []


def test_programming_language_is_not_nlp(taxonomy):
    result = assign_topics("11th Workshop on Virtual Machines and Language Implementations", [], taxonomy)
    assert result["value"] == ["programming-languages"]


def test_related_edition_comes_before_fallback_keywords(taxonomy):
    result = assign_topics("35th International Conference Radioelektronika 2025", [], taxonomy,
                           related=["signal-processing", "antennas-electromagnetics"])
    assert result["method"] == "inherited" and result["value"] == ["signal-processing", "antennas-electromagnetics"]
    assert result["fallback"]


def test_previous_edition_still_comes_before_related(taxonomy):
    result = assign_topics("TritonNext Symposium", [], taxonomy, previous=["robotics"], related=["security"])
    assert result["value"] == ["robotics"] and not result["fallback"]


def test_about_text_is_read(taxonomy):
    result = assign_topics("AIRES 2027 Poster Track", [], taxonomy,
                           about="The First International Symposium on AI Risks in Education and Safeguards")
    assert result["method"] == "keyword_rule"
    assert result["value"] == ["artificial-intelligence", "education"]


def test_parent_conference_after_keywords(taxonomy):
    result = assign_topics("DASIP 2027 Workshop", [], taxonomy, parent=["embedded-systems"])
    assert result["method"] == "inherited" and result["value"] == ["embedded-systems"]
    result = assign_topics("Workshop on Language Models in Society", [], taxonomy, parent=["artificial-intelligence"])
    assert result["value"] == ["nlp"]


def test_listing_tags_need_an_anchor_word_in_the_name(taxonomy):
    civil = assign_topics("10th International Conference on Civil Engineering and Urban Planning", [], taxonomy,
                          listed=["telecommunications", "machine learning"])
    assert civil["value"] == ["civil-engineering"] and civil["method"] == "keyword_rule"
    darkness = assign_topics("Call for Abstracts: Darkness", [], taxonomy,
                             listed=["telecommunications", "machine learning"])
    assert darkness["value"] == [] and darkness["status"] == "unknown"
    it = assign_topics("13th International Conference on Information Technology Convergence and Services", [],
                       taxonomy, listed=["networking", "security", "computer science"])
    assert it["method"] == "source_topic" and it["value"] == ["networking", "security"] and it["fallback"]


def test_unmapped_labels_need_an_anchor_word_in_the_name(taxonomy):
    # Popular categories ticked on a listing site never beat the name; labels
    # that a keyword reads no longer go to the review queue.
    civil = assign_topics("10th International Conference on Civil Engineering and Urban Planning",
                          ["civil engineering", "automation", "communication"], taxonomy)
    assert civil["value"] == ["civil-engineering"] and civil["method"] == "keyword_rule"
    assert civil["unmapped"] == []
    electrical = assign_topics("12th International Conference on Recent Trends in Electrical Engineering",
                               ["electrical engineering", "power electronics"], taxonomy)
    assert electrical["method"] == "keyword_rule" and "power-energy" in electrical["value"]


def test_extract_reads_listing_tags_and_about_text():
    from .conftest import candidate
    record = candidate(source="wikicfp", official=False, title="ABC 2027 : Something", year=2027,
                       extra={"listed_in": ["category:security", "rss:security", "rss:all"]},
                       original={"description": "About security. See https://abc.example.org/security/ now."})
    assert record["listed_raw"] == ["security"]
    assert record["about_raw"] == "About security. See now."


def test_build_fills_topics_from_a_later_edition_and_from_the_parent(tmp_path):
    import json
    import shutil

    from pipeline.normalize import build

    from .conftest import TAXONOMY

    data = tmp_path / "data"
    shutil.copytree(TAXONOMY, data / "taxonomy")
    raw = data / "raw" / "wikicfp"
    raw.mkdir(parents=True)

    def record(source_id, title, when, **fields):
        item = {"schema": "cfp.raw/1", "source": "wikicfp", "source_id": source_id,
                "fetched_at": "2026-12-02T00:00:00Z", "title": title, "location": "Lima, Peru", "when": when,
                "topics": [], "milestones": [{"label": "Submission Deadline", "at": "Jan 10, 2027"}]}
        item.update(fields)
        return json.dumps(item)

    lines = [
        record("1", "QRZ 2026 : 36th International QRZ Conference", "May 3, 2026 - May 5, 2026"),
        record("2", "QRZ 2027 : 37th International QRZ Conference on Antennas", "May 3, 2027 - May 5, 2027"),
        record("3", "HOSTC 2027 : International Conference on Robotics", "Jun 3, 2027 - Jun 5, 2027"),
        record("4", "ODDW 2027 : ODDW 2027 Workshop, co-located with HOSTC 2027", "Jun 2, 2027 - Jun 2, 2027"),
    ]
    (raw / "2026-12-02.jsonl").write_text("\n".join(lines) + "\n")
    result = build.run(tmp_path, generated_at="2026-12-15T00:00:00Z", write=False)
    topics = {edition_id: detail["topics"] for edition_id, detail in result["editions"].items()}
    assert topics["qrz-2027"] == {"value": ["antennas-electromagnetics"], "status": "resolved",
                                  "method": "keyword_rule"}
    assert topics["qrz-2026"]["value"] == ["antennas-electromagnetics"]
    assert topics["qrz-2026"]["method"] == "inherited"
    assert result["editions"]["oddw-2027"]["parent_id"] == "hostc-2027"
    assert topics["oddw-2027"] == {"value": ["robotics"], "status": "resolved", "method": "inherited"}
