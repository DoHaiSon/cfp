"""A page of another year is never attached to an edition.

A series often keeps last year's site up, and a listing can give it for the
next edition: EDAS named ``pimrc2026.ieee-pimrc.org`` as the site of PIMRC
2027, and the official pages adapter read the 2026 dates from it for 2027.
An edition takes a page only when its year matches, from the address, the
title or the dates. A page of another year is never read for it, its
address is never the edition's homepage, and an official record read from
it is left out by the normalizer, so the rule holds for every series and
every year without a reviewer.
"""

import json
import shutil

import pytest

from pipeline.adapters import official_pages as official
from pipeline.adapters.http import Response
from pipeline.normalize import build
from pipeline.normalize.text import names_other_year, url_years
from pipeline.tests.conftest import TAXONOMY, candidate

PIMRC_NAME = "International Symposium on Personal, Indoor and Mobile Radio Communications"
PIMRC_2026 = """<html><head><title>IEEE PIMRC 2026 | Seoul</title></head><body>
<h2>Important Dates</h2><ul>
<li>Symposium Paper Submission Deadline: 16 April 2026</li>
<li>Symposium Acceptance Notification: 01 Jun 2026</li>
<li>Symposium Camera-ready Due: 01 Jul 2026</li>
</ul><a href="/dates/">Dates</a></body></html>"""


@pytest.fixture(scope="module")
def countries():
    """Folded country names of the taxonomy."""
    return official.country_names()


class FakeClient:
    """Client double that answers from a dict."""

    def __init__(self, pages):
        self.pages = pages
        self.log = []

    def get(self, url):
        status, text = self.pages.get(url, (404, ""))
        self.log.append(url)
        return Response(url, status, text)


@pytest.mark.parametrize("url, year, acronym, expected", [
    ("https://pimrc2026.ieee-pimrc.org/", 2027, "PIMRC", True),
    ("https://sgc2026.ieee-smartgridcomm.org", 2027, "SmartGridComm", True),
    ("https://ieee-iscc.computer.org/2026", 2027, "ISCC", True),
    ("https://2027.ieeeicassp.org/", 2027, "ICASSP", False),
    ("https://www.ieee-pimrc.org/", 2027, "PIMRC", False),
    ("https://icassp26.example.org/", 2027, "ICASSP", True),
    ("https://icassp27.example.org/", 2027, "ICASSP", False),
    # Edition numbers and event ids are no years.
    ("https://microarch.org/micro58/", 2025, "MICRO", False),
    ("https://www.ieeelcn.org/prior/LCN50/index.html", 2025, "LCN", False),
    ("https://www.etsi.org/events/upcoming-events/2037-etsi-stq-workshop", 2022, "STQ", False),
    # The date a call was posted, and a query, say nothing of the edition.
    ("https://relcfp.com/2025/11/20/cfp-a-vision/", 2026, "LD", False),
    ("https://conf.example.org/?year=2026", 2027, "CONF", False),
    ("https://pimrc2026.ieee-pimrc.org/", None, "PIMRC", False),
])
def test_names_other_year(url, year, acronym, expected):
    assert names_other_year(url, year, acronym) is expected


def test_url_years_without_an_edition_year():
    assert url_years("https://pimrc2026.ieee-pimrc.org/", "PIMRC") == {2026}
    assert url_years("https://www.ieee-pimrc.org/", "PIMRC") == set()


def test_read_site_skips_the_site_of_another_year(countries):
    client = FakeClient({"https://pimrc2026.ieee-pimrc.org/": (200, PIMRC_2026)})
    result = official.read_site(client, "https://pimrc2026.ieee-pimrc.org/", "PIMRC", 2027, PIMRC_NAME,
                                countries, lambda: True)
    assert result["other_year"] == 2026
    assert result["milestones"] == []
    assert result["when"] is None
    # Its date page is of the same year: nothing more is downloaded.
    assert client.log == ["https://pimrc2026.ieee-pimrc.org/"]


def test_read_site_skips_a_stable_address_whose_title_names_another_year(countries):
    client = FakeClient({"https://www.ieee-pimrc.org/": (200, PIMRC_2026)})
    result = official.read_site(client, "https://www.ieee-pimrc.org/", "PIMRC", 2027, PIMRC_NAME,
                                countries, lambda: True)
    assert result["other_year"] == 2026
    assert result["milestones"] == []


def test_read_site_reads_the_page_of_the_edition_year(countries):
    client = FakeClient({"https://pimrc2026.ieee-pimrc.org/": (200, PIMRC_2026)})
    result = official.read_site(client, "https://pimrc2026.ieee-pimrc.org/", "PIMRC", 2026, PIMRC_NAME,
                                countries, lambda: True)
    assert "other_year" not in result
    assert [item["type"] for item in result["milestones"]] == ["submission", "notification", "camera_ready"]


def test_page_of_other_year_reads_url_then_title():
    assert official.page_of_other_year("https://x.org/2026/", "X 2027", 2027) == 2026
    assert official.page_of_other_year("https://x.org/", "X 2026 | Home", 2027) == 2026
    assert official.page_of_other_year("https://x.org/", "X 2027 | Home", 2027) is None
    assert official.page_of_other_year("https://x.org/", "X | 2026 and 2027", 2027) is None
    assert official.page_of_other_year("https://x.org/", "X Home", 2027) is None
    assert official.page_of_other_year("https://x.org/2026/", "X 2026", None) is None


def official_record():
    """What the official pages adapter stored for PIMRC 2027 before the fix."""
    return {"schema": "cfp.raw/1", "source": "official", "source_id": "pimrc-2027",
            "fetched_at": "2026-12-17T06:57:38Z", "acronym": "IEEE PIMRC", "year": 2027,
            "name": f"2027 IEEE 38th {PIMRC_NAME} (PIMRC)",
            "homepage": "https://pimrc2026.ieee-pimrc.org/", "source_url": "https://pimrc2026.ieee-pimrc.org/",
            "milestones": [{"type": "submission", "label": "Symposium Paper Submission Deadline",
                            "at": "16 April 2026", "track": "main"}]}


def edas_record():
    """PIMRC 2027 on EDAS, which names the 2026 site as its homepage."""
    return {"schema": "cfp.raw/1", "source": "edas", "source_id": "35451", "fetched_at": "2026-12-15T00:00:00Z",
            "acronym": "PIMRC 2027", "year": 2027, "name": f"2027 IEEE {PIMRC_NAME}",
            "homepage": "https://pimrc2026.ieee-pimrc.org/", "location": "Seoul, Korea",
            "milestones": [{"type": "submission", "label": "Paper submission", "at": "2027-04-15T23:59:00Z",
                            "track": "main"}]}


def test_extract_marks_an_official_record_from_another_year():
    found = candidate(**{key: value for key, value in official_record().items() if key != "schema"})
    assert found["other_year_page"] is True
    assert found["homepage"] is None


def test_extract_keeps_another_source_without_the_wrong_homepage():
    found = candidate(**{key: value for key, value in edas_record().items() if key != "schema"})
    assert found["other_year_page"] is False
    assert found["homepage"] is None
    assert found["milestones"]


def test_build_attaches_no_page_of_another_year(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copytree(TAXONOMY, data / "taxonomy")
    (data / "overrides").mkdir()
    for name, record in (("edas/2026-12-15.jsonl", edas_record()), ("official/2026-12-17.jsonl", official_record())):
        path = data / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    result = build.run(tmp_path, generated_at="2026-12-15T00:00:00Z", write=False)
    edition = result["editions"]["pimrc-2027"]
    assert edition["homepage"] is None
    assert [source["source"] for source in edition["sources"]] == ["edas"]
    assert [item["at"][:10] for item in edition["milestones"]] == ["2027-04-15"]


def test_stored_news_lines_never_become_deadlines():
    # Records stored before the adapter knew news lines keep them: the
    # normalizer leaves them out too.
    found = candidate(source="official", source_id="iccais-2026", acronym="ICCAIS", year=2026,
                      source_url="https://iccais.info/2026",
                      milestones=[{"type": "submission", "track": "main", "at": "Aug. 19, 2026",
                                   "label": "Call for Papers, Submission, and Plenary/Invited talk details have been updated"},
                                  {"type": "submission", "track": "main", "at": "Sep. 15, 2026",
                                   "label": "Full Paper Submission Due"}])
    assert [item["at"][:10] for item in found["milestones"]] == ["2026-09-15"]
