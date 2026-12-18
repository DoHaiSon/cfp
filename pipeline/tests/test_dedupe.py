"""Tests for merging and deduplication (plan section 4.2)."""

import pytest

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


def test_easychair_case_distinct_slugs_can_be_different_events():
    first = candidate(source="easychair", source_id="ABC2027", acronym="ABC", year=2027,
                      name="Conference on Marine Biology", start="2027-05-01")
    second = candidate(source="easychair", source_id="abc2027", acronym="ABC", year=2027,
                       name="Congress on Computer Vision", start="2027-10-01")
    assert len(dedupe.merge_within_source([first, second])) == 2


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
                     title="WCNC 2027 : Conference on Clouds and Networked Computing")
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


def series_of(records, tables=None, sources=None):
    """Clusters and series ids of a list of candidate records."""
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source(records))
    return clusters, dedupe.assign_series(clusters, tables, sources)


def edition_ids(records, tables=None, sources=None):
    """Edition id of each cluster, with the cluster's shown name."""
    clusters, series = series_of(records, tables, sources)
    ids = dedupe.assign_edition_ids(series, clusters)
    return sorted((dedupe.representative(cluster)["name"], edition_id) for cluster, edition_id in zip(clusters, ids))


def ids_by_name(records, tables=None, sources=None):
    """Edition id of each cluster, keyed by the cluster's shown name."""
    return dict(edition_ids(records, tables, sources))


def test_record_track_comes_from_the_openreview_venue_id():
    poster = candidate(source="openreview", source_id="AIRES/2027/Poster_Track", acronym="AIRES", year=2027)
    challenge = candidate(source="openreview", source_id="MICCAI.org/2026/Challenge/SynthOCT", acronym="MICCAI")
    symposium = candidate(source="openreview", source_id="AIRES/2027/Symposium", acronym="AIRES", year=2027)
    workshop = candidate(source="openreview", source_id="AAAI.org/2027/Workshop/SAFE", acronym="SAFE")
    edas = candidate(source_id="1", acronym="ICC", year=2027)
    assert [dedupe.track_only(item) for item in (poster, challenge, symposium, workshop, edas)] == [
        True, True, False, False, False]


def test_tracks_of_one_event_on_one_site_merge_within_a_source():
    """AIRES 2027 was published as a symposium and a poster track a day apart."""
    poster = candidate(source="openreview", source_id="AIRES/2027/Poster_Track", acronym="AIRES", year=2027,
                       start="2027-03-21", homepage="https://2027.aires-symposium.org/",
                       name="AIRES 2027 Poster Track")
    symposium = candidate(source="openreview", source_id="AIRES/2027/Symposium", acronym="AIRES", year=2027,
                          start="2027-03-22", homepage="https://2027.aires-symposium.org/", kind="symposium",
                          name="The First International Symposium on AI Risks in Education and Safeguards")
    assert ids_by_name([poster, symposium]) == {
        "The First International Symposium on AI Risks in Education and Safeguards": "aires-2027"}


def test_one_workshop_series_at_two_conferences_stays_two_editions():
    """SAFE ran at AAAI and at ICAD in 2027: one series, two events, stable ids."""
    aaai = candidate(source="openreview", source_id="AAAI.org/2027/Workshop/SAFE", acronym="SAFE", year=2027,
                     start="2027-02-22", homepage="https://www.safeworkshop.org/aaai-2027/",
                     name="Third Workshop on Synthetic & Adversarial ForEnsics")
    icad = candidate(source="openreview", source_id="IEEE.org/ICAD/2027/Workshop/SAFE", acronym="SAFE", year=2027,
                     start="2027-06-29", homepage="https://www.safeworkshop.org/",
                     name="Synthetic & Adversarial ForEnsics (ICAD AI Assurance Track)")
    first = ids_by_name([aaai, icad])
    assert first == ids_by_name([icad, aaai])
    assert first["Third Workshop on Synthetic & Adversarial ForEnsics"] == "safe-2027"
    assert first["Synthetic & Adversarial ForEnsics (ICAD AI Assurance Track)"].startswith("safe-2027-")


def test_same_series_name_ignores_years_ordinals_and_generic_words():
    assert dedupe.same_series_name("2027 IFIP Networking Conference (IFIP Networking 2027)",
                                   "IFIP International Conference on Networking")
    assert dedupe.same_series_name("The Forty-First AAAI Conference on Artificial Intelligence",
                                   "AAAI Conference on Artificial Intelligence", "AAAI")
    assert not dedupe.same_series_name("International Conference on Software Engineering",
                                       "2026 3rd International Conference on Intelligent Communication, "
                                       "Sensing and Electromagnetics", "ICSE")
    assert not dedupe.same_series_name("Interspeech", "Conference of the International Speech Communication "
                                       "Association", "INTERSPEECH")


FSE_TABLES = {"ICORE2026": [
    {"title": "ACM International Conference on the Foundations of Software Engineering (was ESEC/FSE)",
     "acronym": "FSE", "acronym_norm": "FSE", "rank": "A*", "for_codes": []},
    {"title": "International Workshop on Fast Software Encryption", "acronym": "FSE", "acronym_norm": "FSE",
     "rank": "B", "for_codes": []},
]}
SOURCES = [{"id": "ICORE2026", "latest": True}]


def fse_records(acm_years=(2025, 2026), fast_years=(2025, 2026, 2027)):
    """ccfddl records of ACM FSE and of Fast Software Encryption."""
    records = []
    for year in acm_years:
        records.append(candidate(source="ccfddl", official=False, source_id=f"fse{year % 100}", acronym="FSE",
                                 year=year, start=f"{year}-06-23",
                                 homepage=f"https://conf.researchr.org/home/fse-{year}",
                                 name="ACM International Conference on the Foundations of Software Engineering"))
    for year in fast_years:
        records.append(candidate(source="ccfddl", official=False, source_id=f"iacr-fse{year % 100}",
                                 acronym="FSE", year=year, start=f"{year}-03-17",
                                 homepage=f"https://fse.iacr.org/{year}/", name="Fast Software Encryption"))
    return records


def test_plain_acronym_goes_to_the_best_ranked_series_whatever_the_counts():
    """ACM FSE (A*) keeps ``fse`` though Fast Software Encryption has more editions."""
    ids = edition_ids(fse_records(), FSE_TABLES, SOURCES)
    acm = [edition_id for name, edition_id in ids if name.startswith("ACM")]
    fast = [edition_id for name, edition_id in ids if name.startswith("Fast")]
    assert acm == ["fse-2025", "fse-2026"]
    assert len({edition_id.rsplit("-", 1)[0] for edition_id in fast}) == 1 and "fse-2025" not in fast
    # The same ids next year, with one more edition of each, read in another order.
    later = edition_ids(list(reversed(fse_records((2025, 2026, 2027), (2025, 2026, 2027, 2028)))),
                        FSE_TABLES, SOURCES)
    assert set(ids) < set(later)


ICSE_TABLES = {"ICORE2026": [{"title": "International Conference on Software Engineering", "acronym": "ICSE",
                               "acronym_norm": "ICSE", "rank": "A*", "for_codes": []}]}


def test_ranked_series_keeps_the_plain_acronym_over_an_unranked_one():
    tables = ICSE_TABLES
    icse = candidate(source="ccfddl", official=False, source_id="icse26", acronym="ICSE", year=2026,
                     start="2026-04-15", name="International Conference on Software Engineering")
    others = [candidate(source="wikicfp", official=False, source_id=str(9000 + year), acronym="ICSE", year=year,
                        start=f"{year}-12-11",
                        name=f"{year} {year - 2023}rd International Conference on Intelligent Communication, "
                             "Sensing and Electromagnetics")
              for year in (2025, 2026)]
    ids = ids_by_name([icse, *others], tables, SOURCES)
    assert ids["International Conference on Software Engineering"] == "icse-2026"
    hashed = {edition_id for name, edition_id in ids.items() if "Electromagnetics" in name}
    assert len(hashed) == 2 and all(edition_id.startswith("icse-") and edition_id.count("-") == 2
                                    for edition_id in hashed)


def test_hashed_series_id_does_not_depend_on_year_or_ordinal():
    """The hash of a series is the same whichever edition comes first."""
    def hashed_series(*years):
        icse = candidate(source="ccfddl", official=False, source_id="icse26", acronym="ICSE", year=2026,
                         name="International Conference on Software Engineering")
        icse_too = candidate(source="ccfddl", official=False, source_id="icse27", acronym="ICSE", year=2027,
                             name="International Conference on Software Engineering")
        others = [candidate(source="wikicfp", official=False, source_id=str(year), acronym="ICSE", year=year,
                            name=f"{year} {year - 2023}rd International Conference on Intelligent "
                                 f"Communication, Sensing and Electromagnetics (ICSE {year})")
                  for year in years]
        _, series = series_of([icse, icse_too, *others], ICSE_TABLES, SOURCES)
        return {series_id for series_id in series if series_id != "icse"}
    assert hashed_series(2026) == hashed_series(2027) == hashed_series(2025, 2026, 2027)


def test_series_follows_its_site_across_a_rename():
    """WWW became The Web Conference; its site keeps the series together."""
    old = candidate(source="ccfddl", official=False, source_id="www25", acronym="WWW", year=2025,
                    homepage="https://www2025.thewebconf.org/", name="International World Wide Web Conferences")
    new = candidate(source="ccfddl", official=False, source_id="www26", acronym="WWW", year=2026,
                    homepage="https://www2026.thewebconf.org/", name="The Web Conference")
    _, series = series_of([old, new])
    assert series == ["www", "www"]


def test_name_without_distinctive_words_joins_the_main_series():
    full = candidate(source="ccfddl", official=False, source_id="is25", acronym="Interspeech", year=2025,
                     name="Conference of the International Speech Communication Association")
    bare = candidate(source="aideadlines", official=False, source_id="is26", acronym="Interspeech", year=2026,
                     name="Interspeech")
    _, series = series_of([full, bare])
    assert series == ["interspeech", "interspeech"]


def test_challenge_listed_under_the_host_does_not_name_the_conference():
    """An official OpenReview challenge of MICCAI is not what the edition is called."""
    from pipeline.normalize.build import pick

    challenge = candidate(source="openreview", source_id="MICCAI.org/2026/Challenge/BraTS-PEDs", acronym="MICCAI",
                          year=2026, start="2026-09-27", homepage="https://challenges.synapse.org/x",
                          name="BraTS 2026 Challenge: Pre- and Post-Treatment Pediatric Tumor Patients")
    main = candidate(source="ccfddl", official=False, source_id="miccai26", acronym="MICCAI", year=2026,
                     start="2026-09-27", homepage="https://conferences.miccai.org/2026/en/",
                     name="International Conference on Medical Image Computing and Computer Assisted Intervention")
    for cluster in ([challenge, main], [main, challenge]):
        assert dedupe.latest(cluster)["ref"] == challenge["ref"]
        assert dedupe.representative(cluster)["ref"] == main["ref"]
        assert pick(cluster, "name") == main["name"]
        assert pick(cluster, "homepage") == main["homepage"]


def test_signal_and_image_processing_is_not_biomedical_signal_and_image_processing():
    """ICSIP 2027 and ICBIP 2027 share dates and an organizer but are two conferences."""
    icsip = candidate(source="wikicfp", official=False, source_id="203043", acronym="ICSIP", year=2027,
                      when="Jul 16, 2027 - Jul 18, 2027", homepage="http://www.icsip.org/",
                      name="IEEE--2027 12th International Conference on Signal and Image Processing (ICSIP 2027)")
    icbip = candidate(source="wikicfp", official=False, source_id="203774", acronym="ICBIP", year=2027,
                      when="Jul 16, 2027 - Jul 18, 2027", homepage="http://www.icbip.org/",
                      name="2027 12th International Conference on Biomedical Signal and Image Processing (ICBIP 2027)")
    official = candidate(source_id="icbip-2027", acronym="ICBIP", year=2027, when="July 16-18, 2027",
                         homepage="http://www.icbip.org/",
                         name="2027 12th International Conference on Biomedical Signal and Image Processing (ICBIP 2027)")
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source([icsip, icbip, official]))
    acronyms = sorted(sorted({member["acronym"] for member in cluster}) for cluster in clusters)
    assert acronyms == [["ICBIP"], ["ICSIP"]]


def test_title_agreement_reads_former_names_and_drops_noise():
    agreement = dedupe.title_agreement
    assert agreement("2027 IEEE 12th International Conference on Autonomic and Trusted Computing",
                     "International Conference on Advanced and Trusted Computing "
                     "(was International Conference on Autonomic and Trusted Computing)", "ATC")["status"] == "same"
    assert agreement("International Conference on Advanced Technologies for Communications (ATC)",
                     "International Conference on Advanced and Trusted Computing", "ATC")["status"] == "different"
    # Words that only name the society or the kind of meeting do not count.
    assert agreement("Technical Symposium on Computer Science Education",
                     "ACM Special Interest Group on Computer Science Education Conference",
                     "SIGCSE")["status"] in ("same", "subset")
    assert agreement("European Conference on Computer Systems", "Eurosys Conference",
                     "EUROSYS")["status"] == "acronym_only"
    assert dedupe.same_title("Design Automation Conference", "Design Automation Conf", "DAC", exact=True)
    assert not dedupe.same_title("Conference on Signal and Image Processing",
                                 "Conference on Biomedical Signal and Image Processing", "ICSIP", exact=True)


def test_acronym_spelled_by_a_title():
    assert dedupe.spells_acronym("AJCAI", "Australasian Joint Conference on Artificial Intelligence")
    assert dedupe.spells_acronym("ISCAS", "IEEE International Symposium on Circuits and Systems")
    assert not dedupe.spells_acronym("ICSIP", "International Conference on Biomedical Signal and Image Processing")


@pytest.mark.parametrize("text, acronym, generic", [
    ("International Conference on Artificial Intelligence", "ICAI", True),
    ("International Conference in IT & Application", "ICITA", True),
    ("International Conference on Information Technology and Applications", "", True),
    ("CAAI International Conference on Artificial Intelligence", "CICAI", False),
    ("Eurosys Conference", "EUROSYS", False),
    ("International Conference on Advanced and Trusted Computing", "ATC", False),
])
def test_generic_title(text, acronym, generic):
    assert dedupe.generic_title(text, acronym) is generic


def test_event_types():
    assert dedupe.event_types("International Congress on Information, Technology and Applications") == {"congress"}
    assert dedupe.event_types("Workshop on X at the Y Conference (was Symposium on X)") == {"workshop", "conference"}
    assert dedupe.event_types("Eurosys") == set()


def _cp(source_id, acronym, name, start, location):
    return candidate(source="conferencepartner", official=False, source_id=source_id, acronym=acronym, year=2027,
                     name=name, start=start, location=location,
                     source_url=f"https://www.myhuiban.com/conference/{source_id}")


def test_same_name_and_city_without_a_site_is_one_edition():
    listed = candidate(source="ccfddl", official=False, source_id="csfw27", acronym="CSFW", year=2027,
                       name="IEEE Computer Security Foundations Symposium", location="Tokyo, Japan")
    aggregated = _cp("297-2027", "CSF", "IEEE Computer Security Foundations Symposium", "2027-07-26",
                     "Tokyo, Japan")
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([listed, aggregated]))
    assert len(clusters) == 1 and possible == []


def test_lookalike_names_in_other_cities_are_not_reported():
    icra = candidate(source="ccfddl", official=False, source_id="icra27", acronym="ICRA", year=2027,
                     name="IEEE International Conference on Robotics and Automation", start="2027-05-24",
                     location="Seoul, South Korea")
    icras = _cp("2277-2027", "ICRAS", "International Conference on Robotics and Automation Sciences",
                "2027-06-04", "Nagoya, Japan")
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([icra, icras]))
    assert len(clusters) == 2 and possible == []


def test_same_acronym_other_name_city_and_date_is_not_reported():
    european = candidate(source="ccfddl", official=False, source_id="ecai27", acronym="ECAI", year=2027,
                         name="European Conference on Artificial Intelligence", start="2027-10-04",
                         location="Athens, Greece")
    electronics = _cp("1185-2027", "ECAI",
                      "International Conference on Electronics, Computers and Artificial Intelligence",
                      "2027-07-08", "Ploiesti, Romania")
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([european, electronics]))
    assert len(clusters) == 2 and possible == []


def test_same_acronym_close_dates_is_still_reported():
    first = _cp("4385-2027", "AAME", "International Conference on Aerospace, Aerodynamics and Mechatronics Engineering",
                "2027-04-02", "Nanchang, China")
    second = candidate(source="official", source_id="aame-2027", acronym="AAME", year=2027,
                       name="2027 the 10th International Conference on Aeronautical, Aerospace and Mechanical "
                            "Engineering (AAME 2027)", start="2027-03-26", location="Ningbo, Zhejiang, China")
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([first, second]))
    assert len(clusters) == 2 and len(possible) == 1


def test_year_and_ordinal_in_a_name_do_not_split_one_edition():
    official = candidate(source="official", source_id="icispc-2027", acronym="ICISPC", year=2027,
                         name="2027 11th International Conference on Imaging, Signal Processing and "
                              "Communications (ICISPC 2027)")
    aggregated = _cp("2174-2027", "ICISPC", "International Conference on Imaging, Signal Processing and Communication",
                     "2027-07-10", "Kobe, Japan")
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source([official, aggregated]))
    assert len(clusters) == 1


def test_a_merged_record_gives_the_place_that_settles_a_pair():
    official = candidate(source="official", source_id="icse-2027", acronym="ICSE", year=2027,
                         name="IEEE/ACM International Conference on Software Engineering",
                         homepage="https://conf.researchr.org/home/icse-2027")
    listed = candidate(source="ccfddl", official=False, source_id="icse27", acronym="ICSE", year=2027,
                       name="International Conference on Software Engineering", start="2027-04-25",
                       location="Dublin, Ireland", homepage="https://conf.researchr.org/home/icse-2027")
    ase = _cp("168-2027", "ASE", "IEEE/ACM International Conference on Automated Software Engineering",
              "2027-10-24", "El Paso, Texas, USA")
    clusters, possible = dedupe.merge_across_sources(dedupe.merge_within_source([official, listed, ase]))
    assert len(clusters) == 2 and possible == []
