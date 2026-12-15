"""Shared conference platforms and different acronyms do not merge events (section 4.2)."""

from pipeline.normalize import dedupe
from pipeline.normalize.text import is_shared_host, site_of, site_stem

from .conftest import candidate

ICSE_NAME = "International Conference on Software Engineering"
CHASE_NAME = "International Conference on Cooperative and Human Aspects of Software Engineering"


def cluster_refs(records, titles=None):
    """Sorted refs of each cluster the records merge into."""
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source(records), titles=titles)
    return sorted(sorted(item["ref"] for item in cluster) for cluster in clusters)


def test_event_site_on_a_shared_platform_is_in_the_path():
    assert is_shared_host("conf.researchr.org")
    assert site_of("https://conf.researchr.org/home/icse-2027") == "conf.researchr.org/icse-2027"
    assert site_of("https://conf.researchr.org/track/icse-2027/icse-2027-research-track") == \
        "conf.researchr.org/icse-2027"
    assert site_of("https://conf.researchr.org/home/chase-2027") == "conf.researchr.org/chase-2027"
    assert site_of("https://conf.researchr.org/") == ""
    assert site_of("https://easychair.org/cfp/ICSE2027") == ""
    assert site_of("https://sites.google.com/view/bdami2026/home") == "sites.google.com/bdami2026"
    assert site_stem("conf.researchr.org/icse-2027") == site_stem("conf.researchr.org/icse-2026")


def test_co_located_event_under_home_is_its_own_site():
    """popl27.sigplan.org is POPL; /home/pepm-2027 on it is PEPM."""
    assert site_of("https://popl27.sigplan.org/") == "popl27.sigplan.org"
    assert site_of("https://popl27.sigplan.org/home/pepm-2027") == "popl27.sigplan.org/pepm-2027"
    assert site_of("https://kdd2027.kdd.org/") == site_of("https://kdd2027.kdd.org/calls/") == "kdd2027.kdd.org"


def icse_and_chase():
    """ccfddl and official records of ICSE 2027 and of CHASE 2027, held with ICSE."""
    return [
        candidate(source="ccfddl", official=False, source_id="icse27", acronym="ICSE", year=2027,
                  start="2027-04-25", end="2027-05-01", name=ICSE_NAME,
                  homepage="https://conf.researchr.org/home/icse-2027"),
        candidate(source="ccfddl", official=False, source_id="icse-chase27", acronym="ICSE-CHASE", year=2027,
                  start="2027-04-26", end="2027-04-27", name=CHASE_NAME,
                  homepage="https://conf.researchr.org/home/chase-2027"),
        candidate(source="official", source_id="icse-2027", acronym="ICSE", year=2027, name=ICSE_NAME,
                  homepage="https://conf.researchr.org/home/icse-2027"),
        candidate(source="official", source_id="icsechase-2027", acronym="ICSE-CHASE", year=2027, name=CHASE_NAME,
                  homepage="https://conf.researchr.org/home/chase-2027"),
    ]


def test_icse_and_chase_on_one_platform_stay_two_editions():
    records = icse_and_chase()
    icse, chase, official_icse, _ = records
    # One platform, start dates a day apart, ICSE's name a subset of CHASE's:
    # none of it says CHASE is ICSE.
    assert dedupe.signals(icse, official_icse) == ["acronym_year", "host", "name"]
    assert dedupe.signals(official_icse, chase) == []
    assert dedupe.signals(icse, chase) == ["start"]
    assert cluster_refs(records) == [["ccfddl:icse-chase27", "official:icsechase-2027"],
                                     ["ccfddl:icse27", "official:icse-2027"]]
    clusters, _ = dedupe.merge_across_sources(dedupe.merge_within_source(records))
    tables = {"CORE": [{"acronym_norm": "ICSE", "title": ICSE_NAME, "rank": "A*"},
                       {"acronym_norm": "CHASE", "title": CHASE_NAME, "rank": "B"}]}
    series = dedupe.assign_series(clusters, tables, [{"id": "CORE", "latest": True}])
    ids = dedupe.assign_edition_ids(series, clusters)
    by_acronym = {dedupe.latest(cluster)["acronym"]: edition_id for cluster, edition_id in zip(clusters, ids)}
    assert by_acronym == {"ICSE": "icse-2027", "ICSE-CHASE": "icsechase-2027"}


def test_one_event_on_a_shared_platform_still_merges_by_its_site():
    """ESEC/FSE's track page and home page on conf.researchr.org are one site."""
    ccfddl = candidate(source="ccfddl", official=False, source_id="fse27", acronym="FSE", year=2027,
                       start="2027-07-05", end="2027-07-09",
                       name="ACM International Conference on the Foundations of Software Engineering",
                       homepage="https://conf.researchr.org/home/fse-2027")
    official = candidate(source="official", source_id="fse-2027", acronym="FSE", year=2027,
                         name="FSE 2027 Research Papers",
                         homepage="https://conf.researchr.org/track/fse-2027/fse-2027-research-papers")
    assert dedupe.signals(ccfddl, official) == ["acronym_year", "host"]
    assert cluster_refs([ccfddl, official]) == [["ccfddl:fse27", "official:fse-2027"]]


def test_different_acronyms_on_one_site_and_dates_stay_apart():
    """A competition held at COMPSAC shares its site and dates, not its identity."""
    compsac = candidate(source="ccfddl", official=False, source_id="compsac27", acronym="COMPSAC", year=2027,
                        start="2027-07-13", name="International Computer Software and Applications Conference",
                        homepage="https://ieeecompsac.computer.org/2027/")
    stc = candidate(source="wikicfp", official=False, source_id="204153", acronym="STC", year=2027,
                    start="2027-07-13", name="Student Thesis-in-4-Minutes Competition @ COMPSAC 2027",
                    homepage="https://ieeecompsac.computer.org/2027/")
    assert dedupe.signals(compsac, stc) == ["host", "start"]
    assert len(cluster_refs([compsac, stc])) == 2


def test_acronym_aliases_merge_by_affix_or_ranking_title():
    kdd = candidate(source="aideadlines", official=False, source_id="kdd27", acronym="KDD", year=2027,
                    start="2027-08-01", name="ACM SIGKDD Conference on Knowledge Discovery and Data Mining",
                    homepage="https://kdd2027.kdd.org/")
    sigkdd = candidate(source="ccfddl", official=False, source_id="sigkdd27", acronym="SIGKDD", year=2027,
                       start="2027-08-01", name="ACM Knowledge Discovery and Data Mining",
                       homepage="https://kdd2027.kdd.org/")
    assert dedupe.same_acronym("KDD", "SIGKDD") and not dedupe.same_acronym("ICSE", "ICSECHASE")
    assert len(cluster_refs([kdd, sigkdd])) == 1
    joint = candidate(source="aideadlines", official=False, source_id="ijcnlpaacl25", acronym="IJCNLP & AACL",
                      year=2025, start="2025-12-20", homepage="https://2025.aaclnet.org/",
                      name="International Joint Conference on Natural Language Processing & Asia-Pacific "
                           "Chapter of the Association for Computational Linguistics")
    ijcnlp = candidate(source="ccfddl", official=False, source_id="ijcnlp2025", acronym="IJCNLP", year=2025,
                       start="2025-12-20", homepage="https://www.afnlp.org/conferences/ijcnlp2025/",
                       name="International Joint Conference on Natural Language Processing")
    titles = {"IJCNLP": ["International Joint Conference on Natural Language Processing"]}
    assert len(cluster_refs([joint, ijcnlp], titles)) == 1
    assert len(cluster_refs([joint, ijcnlp])) == 2


def test_ranking_title_inside_a_longer_name_or_beside_a_workshop_is_no_alias():
    titles = {"ICML": ["International Conference on Machine Learning"],
              "WCNC": ["IEEE Wireless Communications and Networking Conference"]}
    icml = candidate(source="ccfddl", official=False, source_id="icml27", acronym="ICML", year=2027,
                     name="International Conference on Machine Learning")
    mlsc = candidate(source="wikicfp", official=False, source_id="191787", acronym="MLSC", year=2027,
                     name="8th International Conference on Machine Learning and Soft Computing")
    wcnc = candidate(source="ccfddl", official=False, source_id="wcnc27", acronym="WCNC", year=2027,
                     name="IEEE Wireless Communications and Networking Conference")
    workshop = candidate(source="wikicfp", official=False, source_id="204188", acronym="IEEE WCNC | AI4SecureNets",
                         year=2027, name="IEEE Wireless Communications and Networking Conference (WCNC) | "
                                         "International Workshop on AI Methods for Secure and Resilient Mobile "
                                         "Networks (AI4SecureNets)")
    assert not dedupe.ranking_link(icml, mlsc, titles)
    assert not dedupe.ranking_link(wcnc, workshop, titles)
