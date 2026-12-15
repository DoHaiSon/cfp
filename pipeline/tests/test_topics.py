"""Tests for topic assignment (plan section 4.4)."""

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
