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
    result = assign_topics("Some Symposium", ["Edge AI magic"], taxonomy)
    assert result["unmapped"] == ["Edge AI magic"]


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
                      "reason": None, "unmapped": []}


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
