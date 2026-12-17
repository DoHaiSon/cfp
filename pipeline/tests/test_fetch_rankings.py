"""Tests of when ranking tables are downloaded and how a download is checked."""

from datetime import datetime, timezone

import pytest

from pipeline import fetch_rankings as fr

NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)
ROW = '"{n}","Conference {n}","C{n}","{source}","A","No","4006","",""\n'


def table(source, count):
    return "".join(ROW.format(n=n, source=source) for n in range(1, count + 1))


def test_fixed_table_is_kept_once_downloaded(tmp_path):
    source = {"id": "CORE2021", "portal": "CORE2021", "refresh": "fixed"}
    assert fr.due_reason(source, {}, tmp_path, NOW) == "no kept copy"
    (tmp_path / "CORE2021.csv").write_text("x")
    assert fr.due_reason(source, {"CORE2021": {"fetched_at": "2010-01-01T00:00:00Z"}}, tmp_path, NOW) is None


def test_current_table_checked_again_after_a_year(tmp_path):
    source = {"id": "ICORE2026", "portal": "ICORE2026", "refresh": "yearly"}
    (tmp_path / "ICORE2026.csv").write_text("x")
    fresh = {"ICORE2026": {"fetched_at": "2026-03-01T00:00:00Z"}}
    old = {"ICORE2026": {"fetched_at": "2025-11-01T00:00:00Z"}}
    assert fr.due_reason(source, fresh, tmp_path, NOW) is None
    assert "days old" in fr.due_reason(source, old, tmp_path, NOW)


def test_source_without_download_is_never_due(tmp_path):
    assert fr.due_reason({"id": "MSAR2014", "refresh": "fixed"}, {}, tmp_path, NOW) is None


def test_whole_table_passes():
    assert fr.check_table(table("ICORE2026", 987), "ICORE2026", 987) == 987


@pytest.mark.parametrize("text, expected, previous", [
    (table("ICORE2026", 50), 987, None),
    (table("ICORE2026", 50), None, None),
    (table("CORE2023", 400), None, None),
    ('"1","","C1","ICORE2026","A"\n' * 400, None, None),
    (table("ICORE2026", 400), None, 900),
    ("<!DOCTYPE html><html>sign in</html>", None, None),
])
def test_partial_or_wrong_table_fails(text, expected, previous):
    with pytest.raises(ValueError):
        fr.check_table(text, "ICORE2026", expected, previous)


def test_failed_download_writes_nothing(tmp_path):
    source = {"id": "ICORE2026", "portal": "ICORE2026"}

    def get(url):
        return "Showing 1 to 50 of 987 results" if "Export" not in url else table("ICORE2026", 120)

    with pytest.raises(ValueError):
        fr.fetch_source(source, {}, tmp_path, get)
    assert list(tmp_path.iterdir()) == []


def test_download_is_kept_with_its_record(tmp_path):
    source = {"id": "ICORE2026", "portal": "ICORE2026"}

    def get(url):
        return "Showing 1 to 50 of 987 results" if "Export" not in url else table("ICORE2026", 987)

    manifest = {}
    record = fr.fetch_source(source, manifest, tmp_path, get)
    assert record["rows"] == 987 and record["portal_count"] == 987
    assert (tmp_path / "ICORE2026.csv").exists()
    assert manifest["ICORE2026"]["sha256"]


def search_page(ids):
    return "<table>" + "".join(f'<tr onclick="navigate(\'/conf-ranks/{n}/\')">' for n in ids) + "</table>"


def test_total_counted_by_reading_pages():
    def get(url):
        page = int(url.split("page=")[1].split("&")[0])
        start = (page - 1) * 50
        return search_page(range(start, min(start + 50, 987)))

    assert fr.portal_total("ICORE2026", get, pause=0) == (987, "20 pages read")


def test_total_stops_when_a_page_repeats():
    def get(url):
        return search_page(range(50))

    assert fr.portal_total("ICORE2026", get, pause=0) == (50, "2 pages read")


def test_probe_keeps_away_when_robots_disallows(monkeypatch):
    class Robots:
        def set_url(self, url):
            self.url = url

        def read(self):
            pass

        def can_fetch(self, agent, url):
            return False

    def no_download(*args, **kwargs):
        raise AssertionError("downloaded although robots.txt disallows it")

    monkeypatch.setattr(fr.urllib.robotparser, "RobotFileParser", Robots)
    monkeypatch.setattr(fr.urllib.request, "urlopen", no_download)
    [report] = fr.probe(["https://example.org/table.pdf"])
    assert report == {"url": "https://example.org/table.pdf", "robots_allowed": False}


QUALIS_JS = ('setDataQualis2012(/*!\n* Qualis 2012 Conference Rank Data\n*/'
             '[{"abbrv":"AAAI","name":"Conference on Artificial Intelligence","H":"93","rank":"A1"},'
             '{"abbrv":"3DUI","name":"IEEE Symposium on 3D User Interfaces","H":"18","rank":"B2"}]);')
MSAR_JS = ('setDataMSAR2014(/*!\n* MSAR 2014 Conference Rank Data\n*/'
           '[{"abbrv":"WWW","name":"World Wide Web Conference Series","citations":2922,"H":110,"category":"World Wide Web"},'
           '{"abbrv":null,"name":"Internet Measurement Workshop","citations":141,"H":56,"category":"World Wide Web"}]);')


def test_conferenceranks_files_become_rows():
    assert fr.parse_conferenceranks(QUALIS_JS, "Qualis")[0] == {
        "title": "Conference on Artificial Intelligence", "acronym": "AAAI", "rank": "A1"}
    msar = fr.parse_conferenceranks(MSAR_JS, "MSAR")
    assert msar[1] == {"title": "Internet Measurement Workshop", "acronym": "", "rank": "56", "field": "World Wide Web"}


@pytest.mark.parametrize("text", ["<html>blocked</html>", QUALIS_JS[:120], 'setData([{"abbrv":"X","name":"","rank":"A1"}]);'])
def test_broken_conferenceranks_file_fails(text):
    with pytest.raises(ValueError):
        fr.parse_conferenceranks(text, "Qualis")


def test_page_table_is_kept_as_csv_once(tmp_path):
    source = {"id": "Qualis2012", "family": "Qualis", "refresh": "fixed", "url": "http://example.org/q.js",
              "format": "conferenceranks", "min_rows": 2}
    manifest = {}
    record = fr.fetch_page_source(source, manifest, table_dir=tmp_path, get=lambda url: QUALIS_JS)
    assert record["rows"] == 2
    assert (tmp_path / "Qualis2012.csv").read_text().splitlines()[0] == "title,acronym,rank"
    assert fr.due_reason(source, manifest, table_dir=tmp_path) is None
    with pytest.raises(ValueError):
        fr.fetch_page_source(dict(source, min_rows=3), {}, table_dir=tmp_path / "x", get=lambda url: QUALIS_JS)
