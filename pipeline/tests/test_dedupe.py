"""Tests for merging and deduplication (plan section 4.2)."""

from pipeline.normalize import dedupe

from .conftest import candidate


def test_edas_icca_listed_twice_is_one_group():
    first = candidate(source_id="100", acronym="ICCA", year=2026,
                      name="2026 IEEE International Conference on Control and Automation", when="June 10-13, 2026")
    second = candidate(source_id="101", acronym="ICCA", year=2026,
                       name="2026 IEEE International Conference on Control and Automation", when="June 10-13, 2026")
    groups = dedupe.merge_within_source([first, second])
    assert len(groups) == 1


def test_easychair_slug_variants_are_one_group():
    first = candidate(source="easychair", source_id="tritonnext2027", acronym="TritonNext 2027",
                      name="TritonNext Symposium")
    second = candidate(source="easychair", source_id="tritonnext-2027", acronym="TritonNext 2027",
                       name="TritonNext Symposium")
    assert len(dedupe.merge_within_source([first, second])) == 1


def test_same_acronym_different_year_stays_apart():
    first = candidate(source_id="1", acronym="ICCA", year=2026, name="Conference on Control and Automation")
    second = candidate(source_id="2", acronym="ICCA", year=2027, name="Conference on Control and Automation")
    assert len(dedupe.merge_within_source([first, second])) == 2


def test_two_signals_merge_across_sources():
    edas = candidate(source_id="108", acronym="ICASSP", year=2027, when="May 16-21, 2027",
                     name="IEEE International Conference on Acoustics, Speech and Signal Processing")
    wiki = candidate(source="wikicfp", official=False, source_id="9001", when="May 16, 2027 - May 21, 2027",
                     title="ICASSP 2027 : International Conference on Acoustics, Speech and Signal Processing")
    groups = dedupe.merge_within_source([edas, wiki])
    clusters, possible = dedupe.merge_across_sources(groups)
    assert len(clusters) == 1
    assert possible == []


def test_one_signal_is_a_possible_duplicate():
    edas = candidate(source_id="102", acronym="WCNC", year=2027, when="March 21-24, 2027",
                     name="IEEE Wireless Communications and Networking Conference")
    wiki = candidate(source="wikicfp", official=False, source_id="9002", when="Jan 3, 2027 - Jan 4, 2027",
                     title="WCNC 2027 : Workshop on Clouds and Networked Computing")
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([edas, wiki]))
    assert len(clusters) == 2
    assert len(possible) == 1
    assert possible[0]["signal"] == "acronym_year"


def test_override_pairs_win():
    edas = candidate(source_id="102", acronym="WCNC", year=2027, name="Wireless Communications and Networking")
    wiki = candidate(source="wikicfp", official=False, source_id="9002",
                     title="WCNC 2027 : Workshop on Clouds and Networked Computing")
    groups = dedupe.merge_within_source([edas, wiki])
    clusters, possible = dedupe.merge_across_sources(groups, same_pairs=[["edas:102", "wikicfp:9002"]])
    assert len(clusters) == 1 and possible == []
    clusters, possible = dedupe.merge_across_sources(groups, different_pairs=[["edas:102", "wikicfp:9002"]])
    assert len(clusters) == 2 and possible == []


def test_series_and_edition_ids():
    first = candidate(source_id="1", acronym="ICCA", year=2026, name="Conference on Control and Automation")
    second = candidate(source_id="2", acronym="ICCA", year=2027, name="Conference on Control and Automation")
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source([first, second]))
    series = dedupe.assign_series(clusters)
    assert series == ["icca", "icca"]
    assert sorted(dedupe.assign_edition_ids(series, clusters)) == ["icca-2026", "icca-2027"]


def test_short_name_inside_a_longer_one_does_not_merge_other_acronyms():
    """ICML 2027 is not MLSC 2027, though its name is inside MLSC's name."""
    icml = candidate(source="ccfddl", official=False, source_id="icml27", acronym="ICML", year=2027,
                     when="August 2-4, 2027", name="International Conference on Machine Learning")
    mlsc = candidate(source="wikicfp", official=False, source_id="191787", year=2027,
                     when="Jul 30, 2027 - Jul 31, 2027",
                     title="MLSC 2027 : 8th International Conference on Machine Learning and Soft Computing")
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source([icml, mlsc]))
    assert len(clusters) == 2
    assert dedupe.unrelated_acronyms("ICML", "MLSC")
    assert not dedupe.unrelated_acronyms("KDD", "SIGKDD")
    assert not dedupe.unrelated_acronyms("ICML", "")


def test_main_conference_record_represents_its_tracks():
    """A competition merged into NeurIPS does not give the edition its name."""
    from pipeline.normalize.build import pick

    competition = candidate(source="openreview", source_id="NeurIPS.cc/2026/Competition/SimulacraBench",
                            acronym="NeurIPS", year=2026, start="2026-12-11",
                            name="NeurIPS 2026 SimulacraBench Competition")
    main = candidate(source="openreview", source_id="NeurIPS.cc/2026/Conference", kind="conference",
                     acronym="NeurIPS", year=2026, start="2026-12-06",
                     name="The Fortieth Annual Conference on Neural Information Processing Systems")
    for cluster in ([competition, main], [main, competition]):
        assert dedupe.latest(cluster)["ref"] == "openreview:NeurIPS.cc/2026/Conference"
        assert pick(cluster, "name") == "The Fortieth Annual Conference on Neural Information Processing Systems"
        assert pick(cluster, "start") == "2026-12-06"
