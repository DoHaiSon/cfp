"""Tests for reading source labels that source_topic_map.yaml does not list."""

import pytest

from pipeline.normalize.label_topics import clean_label
from pipeline.normalize.topics import assign_topics


@pytest.mark.parametrize("label, cleaned", [
    ("1. multi-agent systems", "multi agent systems"),
    ("natural-language-processing", "natural language processing"),
    ("security/ defence studies/", "security defence studies"),
    ("Industry 4,0", "industry 4.0"),
    ("secure systems.", "secure systems"),
    ("", ""),
])
def test_clean_label(label, cleaned):
    assert clean_label(label) == cleaned


@pytest.mark.parametrize("label, topics", [
    ("networks", ["networking"]),
    ("6G", ["wireless"]),
    ("5GA", ["wireless"]),
    ("B5G", ["wireless"]),
    ("computer-graphics", ["graphics"]),
    ("1. multi-agent systems", ["artificial-intelligence"]),
    ("AI", ["artificial-intelligence"]),
    ("history", ["humanities"]),
    ("political science", ["political-science"]),
    ("mechanical engineering", ["mechanical-engineering"]),
    ("signal processing for communic", ["signal-processing"]),
])
def test_keyword_labels(taxonomy, label, topics):
    kind, value = taxonomy.labels.resolve(label)
    assert kind == "keyword" and value == topics


@pytest.mark.parametrize("label, topic", [
    ("artificial intelligene", "artificial-intelligence"),
    ("natural langugge processing", "nlp"),
    ("socilogy", "sociology"),
])
def test_misspelt_labels(taxonomy, label, topic):
    kind, value = taxonomy.labels.resolve(label)
    assert kind == "keyword" and topic in value


def test_misspelling_needs_the_same_first_letter(taxonomy):
    assert taxonomy.labels.resolve("omputing")[0] != "keyword"


@pytest.mark.parametrize("label, topic", [
    ("computer science", "computing-general"),
    ("information technology", "computing-general"),
    ("engineering", "engineering-general"),
])
def test_general_labels(taxonomy, label, topic):
    assert taxonomy.labels.resolve(label) == ("general", [topic])


def test_ignored_label_names_no_field(taxonomy):
    assert taxonomy.labels.resolve("applications") == ("ignored", [])


def test_cleaned_label_found_in_the_map_is_a_mapped_label(taxonomy):
    result = assign_topics("Some Symposium", ["human-computer-interaction"], taxonomy)
    assert result["value"] == ["hci"] and result["fallback"] is False


def test_keyword_labels_leave_the_review_queue(taxonomy):
    result = assign_topics("Some Symposium", ["networks", "computer science", "applications", "zzz unknown"],
                           taxonomy)
    assert result["unmapped"] == ["zzz unknown"]


def test_keyword_label_gives_a_weak_topic_when_nothing_else_does(taxonomy):
    result = assign_topics("Call for Abstracts: Darkness", ["anthropology", "cultural studies", "history"], taxonomy)
    assert result["method"] == "source_topic" and result["fallback"] is True
    assert set(result["value"]) == {"sociology", "humanities"}


def test_keyword_label_never_beats_the_name(taxonomy):
    # WikiCFP organizers tick popular categories: the name decides.
    result = assign_topics("International Conference on Civil Engineering and Urban Planning",
                           ["communication", "automation"], taxonomy)
    assert result["value"] == ["civil-engineering"]


def test_keyword_label_never_beats_the_previous_edition(taxonomy):
    result = assign_topics("TritonNext Symposium", ["history"], taxonomy, previous=["machine-learning"])
    assert result["value"] == ["machine-learning"]


def test_general_topic_from_the_name_comes_last(taxonomy):
    result = assign_topics("International Conference on Computer Science, Engineering and Information Technology",
                           [], taxonomy)
    assert result["value"] == ["computing-general", "engineering-general"] and result["fallback"] is True


def test_general_topic_never_hides_a_field(taxonomy):
    result = assign_topics("International Conference on Computing and Signal Processing", [], taxonomy)
    assert result["value"] == ["signal-processing"]


def test_general_topic_comes_after_the_parent_conference(taxonomy):
    result = assign_topics("Some Workshop on Computing", [], taxonomy, parent=["machine-learning"])
    assert result["value"] == ["machine-learning"]


@pytest.mark.parametrize("name, topic", [
    ("International Conference on Advanced Composite Materials", "materials"),
    ("International Congress of Mechanical Engineering", "mechanical-engineering"),
    ("International Conference on Mathematics and Statistics", "mathematics"),
    ("The First Scientific Conference of the College of Agriculture", "environment"),
    ("ACM International Conference on Distributed and Event\u2010Based Systems", "distributed-systems"),
    ("Tenth International Conference on Applied Category Theory", "theory"),
])
def test_names_that_had_no_topic(taxonomy, name, topic):
    assert topic in assign_topics(name, [], taxonomy)["value"]


@pytest.mark.parametrize("name, wrong", [
    ("Workshop on Automated Knowledge Base Construction", "civil-engineering"),
    ("Bridging Optimal Transport and Learning", "transportation"),
    ("Agentic Approaches to Architecture Workshop @ MICRO", "civil-engineering"),
    ("23rd International Conference Mobile Learning", "wireless"),
])
def test_new_words_do_not_misfire(taxonomy, name, wrong):
    assert wrong not in assign_topics(name, [], taxonomy)["value"]


def test_topic_labels_with_commas_are_whole(taxonomy):
    labels = {topic["id"]: topic["en"] for topic in taxonomy.topics}
    assert labels["antennas-electromagnetics"] == "Antennas, microwaves and electromagnetics"
    assert labels["humanities"] == "Humanities, history and arts"
