"""Tests of the search for websites that no source links."""

from datetime import date

from pipeline.adapters import homepage_search as search
from pipeline.adapters import official_pages as official

TODAY = date(2026, 12, 18)
ISFF = {"id": "10thisff-2027", "acronym": "10th ISFF", "year": 2027, "start": "2027-03-29",
        "name": "The 10th International Symposium on Flash Floods in Wadi Systems", "homepage": None,
        "sources": [{"source": "easychair"}], "milestones": []}


def test_pick_skips_aggregators_and_other_years():
    results = [
        {"url": "https://easychair.org/cfp/10th_ISFF2027", "title": "ISFF2027"},
        {"url": "https://www.clocate.com/isff/1", "title": "ISFF 2027"},
        {"url": "https://isff2025.example.org/", "title": "ISFF 2025"},
        {"url": "https://wadi.example.jp/", "title": "Flash floods symposium"},
        {"url": "https://isff2027.example.jp/", "title": "10th ISFF - Kyoto"},
    ]
    assert search.pick(results, ISFF) == "https://isff2027.example.jp/"


def test_run_searches_once_and_records_misses():
    found = {}
    calls = []

    def searcher(query, key):
        calls.append(query)
        return [{"url": "https://isff2027.example.jp/", "title": "ISFF 2027"}]

    other = dict(ISFF, id="old-2025", year=2025, start="2025-03-01")
    linked = dict(ISFF, id="linked-2027", homepage="https://linked.example.org/")
    assert search.run([ISFF, other, linked], found, TODAY, "key", searcher=searcher) == (1, 1)
    assert calls == ["ISFF 2027 The 10th International Symposium on Flash Floods in Wadi Systems"]
    assert found["10thisff-2027"]["url"] == "https://isff2027.example.jp/"
    assert search.run([ISFF], found, TODAY, "key", searcher=searcher) == (0, 0)


def test_official_reads_a_found_website_and_checks_it_names_the_edition():
    found = {"10thisff-2027": {"url": "https://isff2027.example.jp/"}}
    chosen = official.select_editions([ISFF], TODAY, found)
    assert chosen[0][0]["homepage"] == "https://isff2027.example.jp/"
    assert chosen[0][0]["homepage_searched"]
    assert official.select_editions([ISFF], TODAY) == []
    assert official.names_edition("Welcome to ISFF, Kyoto, March 2027", ISFF)
    assert not official.names_edition("Welcome to ISFF 2025", ISFF)


def test_only_editions_listed_by_easychair_alone_are_searched():
    wikicfp = dict(ISFF, id="w-2027", sources=[{"source": "wikicfp"}])
    both = dict(ISFF, id="b-2027", sources=[{"source": "easychair"}, {"source": "wikicfp"}])
    assert [e["id"] for e in search.targets([ISFF, wikicfp, both], {}, TODAY)] == ["10thisff-2027"]


def test_found_website_that_names_the_edition_is_kept_without_dates():
    from pipeline.tests.test_official_pages import FakeClient
    site = "https://isff2027.example.jp/"
    found = {ISFF["id"]: {"url": site}}
    pages = {site: (200, "<html><body><h1>10th ISFF 2027</h1><p>Flash floods in wadi systems.</p></body></html>")}
    records, _ = official.run(FakeClient(pages), TODAY, [ISFF], [], "2026-12-18T00:00:00Z",
                              log=lambda line: None, found=found)
    assert [record["homepage"] for record in records] == [site]
    other = {site: (200, "<html><body><h1>Some other meeting</h1></body></html>")}
    records, _ = official.run(FakeClient(other), TODAY, [ISFF], [], "2026-12-18T00:00:00Z",
                              log=lambda line: None, found=found)
    assert records == []
