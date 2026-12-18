"""Tests of the official homepage adapter (source ``official``)."""

import json
from datetime import date
from pathlib import Path

import jsonschema
import pytest
import yaml

from pipeline.adapters import official_pages as official
from pipeline.adapters.http import Response
from pipeline.tests.conftest import candidate

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "official"
REPO = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))
ATMAE_NAME = "International Conference on Advanced Technologies in Mechanical, Automotive and Energy Engineering"
ICCIES_NAME = "International Conference on Computational Intelligence in Engineering Science"
GSETS_NAME = "International Conference on Green Solutions and Emerging Technologies for Sustainability"


def page(name):
    """Text of a fixture page."""
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def countries():
    """Folded country names of the taxonomy."""
    return official.country_names()


class FakeClient:
    """Client double that answers from a dict and logs like PoliteClient."""

    def __init__(self, pages):
        self.pages = pages
        self.log = []

    def get(self, url):
        status, text = self.pages.get(url, (404, ""))
        self.log.append((url, status))
        return Response(url, status, text)

    def summary(self):
        counts = {}
        for _, status in self.log:
            counts[status] = counts.get(status, 0) + 1
        return counts


def by_type(milestones):
    """Milestones keyed by type."""
    return {item["type"]: item for item in milestones}


def test_atmae_important_dates_and_title_block(countries):
    result = official.extract_page(page("atmae-2027.html"), "ATMAE", 2027, ATMAE_NAME, countries)
    found = by_type(result["milestones"])
    assert found["submission"]["at"] == "February 15, 2027"
    assert found["submission"]["label"] == "Manuscript submission deadline"
    assert found["notification"]["at"] == "April 19, 2027"
    assert found["camera_ready"]["at"] == "April 30, 2027"
    assert found["registration"]["at"] == "May 7, 2027"
    assert result["when"] == "July 16–17, 2027"
    assert result["location"] == "Da Nang, Vietnam"
    assert "important_dates" in result["found"]


def test_iccies_home_has_no_dates_but_links_to_them(countries):
    result = official.extract_page(page("iccies-2027.html"), "ICCIES", 2027, ICCIES_NAME, countries)
    assert result["milestones"] == []
    # "2027, April 13-15" is read by the normalizer as a start only, so the
    # full range written lower on the page is preferred.
    assert result["when"] == "13 - 15 April 2027"
    assert result["location"] == "Ho Chi Minh City, Vietnam"
    links = official.date_links("https://iccies.tdtu.edu.vn/2027/", result["links"])
    assert links[0] == "https://iccies.tdtu.edu.vn/2027/dates/"
    assert len(links) <= 2


def test_gsets_struck_dates_and_labelled_lines(countries):
    result = official.extract_page(page("gsets-2027.html"), "GSETS", 2027, GSETS_NAME, countries)
    found = by_type(result["milestones"])
    # Both abstract dates are struck (closed): the extended one is the latest.
    assert found["abstract"]["at"] == "23 November, 2026"
    assert found["abstract"]["previous"] == ["7 November, 2026"]
    assert found["submission"]["at"] == "31 December, 2026"
    assert found["registration"]["at"] == "10 March, 2027"
    # "Abstract acceptance" and "Estimated review" are not main-track deadlines.
    assert "notification" not in found
    assert set(found) == {"abstract", "submission", "registration"}
    assert result["when"] == "8 - 10 April, 2027"
    assert result["location"] == "Ho Chi Minh City, Vietnam"
    assert result["venue"] == "HUTECH University (Thu Duc Campus), Ho Chi Minh City, Vietnam"


def test_table_with_struck_extended_zone_and_excluded_rows(countries):
    html = """<html><body><h1>FOO 2027</h1><h2>Important Dates (UTC-12h)</h2><table>
    <tr><td>Paper Submission</td><td><del>March 1, 2027</del> March 15, 2027</td></tr>
    <tr><td>Abstract registration</td><td>Feb 20, 2027 23:59 AoE</td></tr>
    <tr><td>Notification</td><td>May 1, 2027 (extended from April 20, 2027)</td></tr>
    <tr><td>Workshop proposals</td><td>Jan 10, 2027</td></tr>
    <tr><td>Conference</td><td>June 10-12, 2027</td></tr>
    <tr><td>Camera ready</td><td>May 20, 2025</td></tr>
    </table><h2>Venue</h2><p>Hanoi, Vietnam</p></body></html>"""
    result = official.extract_page(html, "FOO", 2027, None, countries)
    found = by_type(result["milestones"])
    assert found["submission"]["at"] == "March 15, 2027"
    assert found["submission"]["previous"] == ["March 1, 2027"]
    assert found["submission"]["timezone"] == "UTC-12"
    assert found["abstract"]["at"] == "Feb 20, 2027 23:59"
    assert found["abstract"]["timezone"] == "AoE"
    assert found["notification"]["at"] == "May 1, 2027"
    assert found["notification"]["previous"] == ["April 20, 2027"]
    # 2025 is too early for a 2027 edition.
    assert "camera_ready" not in found
    assert result["when"] == "June 10-12, 2027"
    assert result["location"] == "Hanoi, Vietnam"


def test_vietnamese_labels(countries):
    html = """<html><body><h2>REV-ECIT 2026</h2><h3>Thời hạn quan trọng</h3><ul>
    <li>Hạn nộp: 15/10/2026</li><li>Hạn thông báo kết quả: 20/11/2026</li>
    <li>Hạn nộp bản in: 26/11/2026</li><li>Ngày diễn ra Hội nghị: 19/12/2026</li></ul></body></html>"""
    result = official.extract_page(html, "REV-ECIT", 2026, None, countries)
    found = by_type(result["milestones"])
    assert found["submission"]["at"] == "15/10/2026"
    assert found["notification"]["at"] == "20/11/2026"
    assert found["camera_ready"]["at"] == "26/11/2026"
    assert result["when"] == "19/12/2026"


def test_dates_without_label_are_ignored(countries):
    html = """<html><body><h1>BAR 2027</h1><p>News</p><p>02 Nov 2026</p><p>Submission system is opened.</p>
    <p>We met on 3 March 2027 in the lab.</p><div>Deadline extended – BAR 2027</div></body></html>"""
    result = official.extract_page(html, "BAR", 2027, None, countries)
    assert result["milestones"] == []
    assert result["when"] is None
    assert result["location"] is None


def test_ambiguous_line_is_skipped(countries):
    html = """<html><body><h2>Important dates</h2><ul>
    <li>Paper submission: March 1, 2027 or March 8, 2027</li></ul></body></html>"""
    result = official.extract_page(html, "BAZ", 2027, None, countries)
    assert result["milestones"] == []


@pytest.mark.parametrize("label, expected", [
    ("Manuscript submission deadline", "submission"),
    ("Full-text Submission Deadline", "submission"),
    ("Deadline for Abstract submission", "abstract"),
    ("Notification of paper acceptance", "notification"),
    ("Camera-ready deadline", "camera_ready"),
    ("Early-bird registration", "registration"),
    ("Paper registration", "submission"),
    ("Hạn nộp bản in", "camera_ready"),
    ("Toàn văn báo cáo", "submission"),
    ("Abstract acceptance", None),
    ("Workshop proposals due", None),
    ("Submission system opens", None),
    ("Estimated review", None),
    ("", None),
])
def test_milestone_type(label, expected):
    assert official.milestone_type(label) == expected


def test_read_site_follows_date_link(countries):
    dates_page = """<html><body><h2>Important Dates</h2><ul>
    <li>Paper submission: 15 January 2027</li><li>Notification: 1 March 2027</li></ul></body></html>"""
    client = FakeClient({
        "https://iccies.tdtu.edu.vn/2027/": (200, page("iccies-2027.html")),
        "https://iccies.tdtu.edu.vn/2027/dates/": (200, dates_page),
    })
    result = official.read_site(client, "https://iccies.tdtu.edu.vn/2027/", "ICCIES", 2027, ICCIES_NAME,
                                countries, lambda: True)
    assert [url for url, _ in client.log] == ["https://iccies.tdtu.edu.vn/2027/", "https://iccies.tdtu.edu.vn/2027/dates/"]
    assert result["source_url"] == "https://iccies.tdtu.edu.vn/2027/dates/"
    assert by_type(result["milestones"])["submission"]["at"] == "15 January 2027"
    assert result["when"] == "13 - 15 April 2027"


def test_select_editions():
    today = date(2026, 12, 15)
    editions = [
        {"id": "a-2027", "acronym": "A", "year": 2027, "start": "2027-05-01", "end": "2027-05-03",
         "homepage": "https://a.example.org/", "country": {"value": "VN", "status": "resolved"},
         "milestones": [{"type": "submission", "track": "main", "at": "x", "status": "confirmed", "time_assumed": False}]},
        {"id": "b-2027", "acronym": "B", "year": 2027, "start": None, "homepage": "https://b.example.org/",
         "country": {"value": None, "status": "unknown"}, "milestones": []},
        {"id": "c-2027", "acronym": "C", "year": 2027, "start": "2027-06-01", "homepage": "https://easychair.org/cfp/C",
         "milestones": []},
        {"id": "d-2026", "acronym": "D", "year": 2026, "start": "2026-01-01", "homepage": "https://d.example.org/",
         "milestones": []},
        {"id": "e-2027", "acronym": "E", "year": 2027, "start": "2027-07-01", "end": "2027-07-02",
         "homepage": "https://e.example.org/", "country": {"value": "FR", "status": "resolved"},
         "milestones": [{"type": "submission", "track": "main", "at": "x", "status": "confirmed", "time_assumed": True}]},
    ]
    chosen = official.select_editions(editions, today)
    assert [edition["id"] for edition, _ in chosen] == ["b-2027", "e-2027"]
    assert chosen[0][1] == ["submission", "dates", "country"]
    assert chosen[1][1] == ["confirmed"]


def test_series_config_is_well_formed():
    series = official.load_series()
    slugs = [entry["slug"] for entry in series]
    assert len(slugs) == len(set(slugs)) >= 10
    for entry in series:
        assert entry["kind"] in ("international", "national")
        assert bool(entry.get("url_template")) != bool(entry.get("homepage"))
        if entry.get("url_template"):
            assert "{year}" in entry["url_template"]
        assert entry["acronym"] and entry["name"]


def test_run_builds_valid_records():
    series = yaml.safe_load("""
- slug: atmae
  acronym: ATMAE
  name: International Conference on Advanced Technologies in Mechanical, Automotive and Energy Engineering
  kind: international
  url_template: https://atmae{year}.udn.vn/
  topics: [Power Systems]
- slug: gone
  acronym: GONE
  name: Gone Conference
  kind: national
  homepage: https://gone.example.vn/
""")
    edition = {"id": "gsets-2027", "acronym": "GSETS", "year": 2027, "name": GSETS_NAME, "start": None, "end": None,
               "homepage": "https://www.hutech.edu.vn/gsets2027", "country": {"value": None, "status": "unknown"},
               "milestones": []}
    client = FakeClient({
        "https://atmae2027.udn.vn/": (200, page("atmae-2027.html")),
        "https://www.hutech.edu.vn/gsets2027": (200, page("gsets-2027.html")),
        "https://gone.example.vn/": (403, ""),
    })
    lines = []
    records, visits = official.run(client, date(2026, 12, 15), [edition], series, "2026-12-15T04:07:00Z",
                                   log=lines.append)
    ids = sorted(record["source_id"] for record in records)
    assert ids == ["atmae-2027", "gsets-2027"]
    assert any("gone" in line and "403" in line for line in lines)
    assert any("atmae2026" in line and "404" in line for line in lines)
    for record in records:
        jsonschema.validate(record, SCHEMA)
        assert record["source"] == "official"
    atmae = next(record for record in records if record["source_id"] == "atmae-2027")
    assert atmae["country"] == "Vietnam"
    assert atmae["extra"]["series"] == "atmae"
    built = candidate(source="official", **{key: value for key, value in atmae.items() if key != "source"})
    assert built["acronym"] == "ATMAE" and built["year"] == 2027
    assert built["country_hint"] == "Vietnam"
    assert built["start"] == "2027-07-16" and built["end"] == "2027-07-17"
    assert {item["type"]: item["at"][:10] for item in built["milestones"]} == {
        "submission": "2027-02-15", "notification": "2027-04-19", "camera_ready": "2027-04-30",
        "registration": "2027-05-07"}
    assert all(item["status"] == "confirmed" for item in built["milestones"])
    gsets = next(record for record in records if record["source_id"] == "gsets-2027")
    assert gsets["extra"]["edition_id"] == "gsets-2027"
    built = candidate(source="official", **{key: value for key, value in gsets.items() if key != "source"})
    assert built["acronym"] == "GSETS" and built["year"] == 2027
    assert built["start"] == "2027-04-08" and built["end"] == "2027-04-10"
    abstract = next(item for item in built["milestones"] if item["type"] == "abstract")
    assert abstract["at"].startswith("2026-11-23") and abstract["previous"][0].startswith("2026-11-07")


def test_stable_homepage_uses_the_named_edition():
    series = [{"slug": "x", "acronym": "XCONF", "name": "X Conference on Things", "kind": "national",
               "homepage": "https://x.example.vn/"}]
    html = """<html><body><h1>XCONF 2026</h1><h2>Important dates</h2>
    <ul><li>Paper submission: 1 July 2026</li></ul></body></html>"""
    client = FakeClient({"https://x.example.vn/": (200, html)})
    records, _ = official.run(client, date(2026, 12, 15), [], series, "2026-12-15T04:07:00Z", log=lambda line: None)
    assert [record["source_id"] for record in records] == ["x-2026"]
    assert records[0]["milestones"][0]["at"] == "1 July 2026"


def test_request_cap_stops_the_run():
    series = [{"slug": "s%d" % index, "acronym": "S%d" % index, "name": "S", "kind": "national",
               "homepage": "https://s%d.example.vn/" % index} for index in range(5)]
    client = FakeClient({})
    official.run(client, date(2026, 12, 15), [], series, "2026-12-15T04:07:00Z", max_requests=2,
                 log=lambda line: None)
    assert len(client.log) == 2


def test_city_tail_drops_leading_words():
    from pipeline.adapters.official_pages import city_tail
    assert city_tail("Transportation in Quy Nhon") == "Quy Nhon"
    assert city_tail("We look forward to welcoming the community to Ho Chi Minh City") == "Ho Chi Minh City"
    assert city_tail("Da Nang City") == "Da Nang City"
    assert city_tail("VinUniversity") == "VinUniversity"


def test_series_leave_part_of_the_cap_for_gap_filling():
    series = [{"slug": "s%d" % index, "acronym": "S%d" % index, "name": "S", "kind": "national",
               "homepage": "https://s%d.example.vn/" % index} for index in range(20)]
    editions = [{"id": "b-2027", "acronym": "B", "year": 2027, "start": None, "homepage": "https://b.example.org/",
                 "milestones": []}]
    client = FakeClient({})
    official.run(client, date(2026, 12, 15), editions, series, "2026-12-15T04:07:00Z", max_requests=10,
                 log=lambda line: None, reference_share=0.6)
    visited = [url for url, _ in client.log]
    assert any(url.startswith("https://b.example.org/") for url in visited)
    assert len([url for url in visited if ".example.vn" in url]) <= 6


def test_reference_slug_is_the_acronym():
    targets = official.reference_targets(
        [{"acronym": "NDSS", "name": "Network and Distributed System Security Symposium", "field": "security",
          "aliases": ["ISOC NDSS"], "homepage": "https://www.ndss-symposium.org/"}], [], date(2026, 12, 15))
    assert targets[0]["series"]["slug"] == "ndss"


def test_series_page_leads_to_the_edition_site():
    links = [("/esorics/past", "Past editions"), ("https://www.esorics2026.org/", "ESORICS 2026"),
             ("https://www.esorics2027.org", "ESORICS 2027 will be held in Vienna")]
    assert official.edition_link("https://conf.laas.fr/esorics", links, "ESORICS", 2027) == "https://www.esorics2027.org"
    assert official.edition_link("https://ieee-icnp.org/", [("https://icnp27.cs.ucr.edu/", "IEEE ICNP")],
                                 "ICNP", 2027) == "https://icnp27.cs.ucr.edu/"
    assert official.edition_link("https://ieee-icnp.org/", [("https://icnp26.cs.ucr.edu/", "")], "ICNP", 2027) is None


def test_reference_homepage_follows_the_edition_site():
    series_page = ('<html><body><h1>ESORICS</h1><p>ESORICS 2027 will be held in Vienna, Austria.</p>'
                   '<a href="https://www.esorics2027.org/">ESORICS 2027</a></body></html>')
    edition_site = ('<html><body><h1>ESORICS 2027</h1><h2>Important Dates</h2><ul>'
                    '<li>Paper submission deadline: April 10, 2027</li>'
                    '<li>Notification: June 20, 2027</li></ul></body></html>')
    client = FakeClient({"https://conf.laas.fr/esorics": (200, series_page),
                         "https://www.esorics2027.org/": (200, edition_site)})
    reference = [{"acronym": "ESORICS", "name": "European Symposium on Research in Computer Security",
                  "field": "security", "homepage": "https://conf.laas.fr/esorics"}]
    records, _ = official.run(client, date(2026, 12, 15), [], [], "2026-12-15T04:07:00Z", max_requests=20,
                              log=lambda line: None, reference=reference)
    assert len(records) == 1
    assert records[0]["year"] == 2027 and records[0]["homepage"] == "https://www.esorics2027.org/"
    assert any(m["type"] == "submission" for m in records[0]["milestones"])


def tracked(milestones):
    """Milestones as ``(track, type, date text)`` triples."""
    return [(item["track"], item["type"], item["at"]) for item in milestones]


def test_running_text_is_no_deadline(countries):
    # ISCA 2027: the call for papers opens with a sentence that ends with the
    # event's last day; it is not the paper deadline.
    html = """<html><body><h1>ISCA 2027</h1><h2>Call for Papers</h2>
    <p>The International Symposium on Computer Architecture is the premier forum for new ideas and
    experimental results in computer architecture. In 2027 the 54th edition of ISCA will be held in
    Atlanta, USA from June 5 to June 9, 2027. Submissions are welcome.</p>
    </body></html>"""
    result = official.extract_page(html, "ISCA", 2027, None, countries)
    assert result["milestones"] == []


def test_dates_table_keeps_main_track_rounds(countries):
    # ECOOP 2027 lists every track in one table; rounds of the technical
    # papers get their own cycle, other tracks are left out.
    rows = [
        ("Mon 11 - Fri 15 Jan 2027", "Technical Papers", "Round 1 Author response period"),
        ("Thu 28 Jan 2027", "Technical Papers", "Round 1 Notification"),
        ("Fri 5 Feb 2027", "Artifact Evaluation", "Round 1 Artifact Submission"),
        ("Thu 11 Feb 2027", "Technical Papers", "Round 2 Submissions"),
        ("Mon 15 Feb 2027", "FTfJP", "Submission deadline"),
        ("Thu 8 Apr 2027", "Technical Papers", "Round 2 Notification"),
        ("Thu 29 Apr 2027", "FTfJP", "Camera-ready"),
        ("Thu 19 Nov 2026", "Technical Papers", "Round 1 submissions"),
    ]
    body = "".join(f"<tr><td>{when}</td><td>{track}</td><td>{what}</td></tr>" for when, track, what in rows)
    html = f"<html><body><h2>Important Dates</h2><table>{body}</table></body></html>"
    result = official.extract_page(html, "ECOOP", 2027, None, countries)
    assert tracked(result["milestones"]) == [
        ("cycle 1", "submission", "19 Nov 2026"),
        ("cycle 1", "notification", "28 Jan 2027"),
        ("cycle 2", "submission", "11 Feb 2027"),
        ("cycle 2", "notification", "8 Apr 2027"),
    ]


def test_round_in_brackets_names_the_cycle(countries):
    # OOPSLA 2027 writes the round after the label, in brackets.
    items = [
        ("Fri 18 Dec 2026", "Author Notification (Round 1)"),
        ("Fri 22 Jan 2027", "Revision submission (Round 1)"),
        ("Fri 5 Mar 2027", "Camera Ready (Round 1)"),
        ("Wed 7 Apr 2027", "Submission (Round 2)"),
        ("Fri 2 Jul 2027", "Author Notification (Round 2)"),
        ("Fri 27 Aug 2027", "Camera Ready (Round 2)"),
        ("Wed 14 Oct 2026", "Submission (Round 1)"),
    ]
    body = "".join(f"<tr><td>{when}<br>{what}</td></tr>" for when, what in items)
    html = f"<html><body><h3>Important Dates AoE (UTC-12h)</h3><table>{body}</table></body></html>"
    result = official.extract_page(html, "OOPSLA", 2027, None, countries)
    assert [(track, kind) for track, kind, _ in tracked(result["milestones"])] == [
        ("cycle 1", "submission"), ("cycle 1", "notification"), ("cycle 1", "camera_ready"),
        ("cycle 2", "submission"), ("cycle 2", "notification"), ("cycle 2", "camera_ready"),
    ]
    assert not [item for item in result["milestones"] if item["track"] == "main"]


def test_final_submission_before_notification_is_the_paper(countries):
    # WASPAA: abstract, then the full paper ("final submission"), then the
    # notification and the camera-ready version.
    html = """<html><body><h2>Important Dates</h2><ul>
    <li>Abstract submission deadline: April 14, 2027</li>
    <li>Final submission deadline: April 21, 2027</li>
    <li>Acceptance notification: July 2, 2027</li>
    <li>Camera ready deadline: July 16, 2027</li>
    <li>Workshop: September 19–22, 2027</li></ul></body></html>"""
    result = official.extract_page(html, "WASPAA", 2027, None, countries)
    assert tracked(result["milestones"]) == [
        ("main", "abstract", "April 14, 2027"),
        ("main", "submission", "April 21, 2027"),
        ("main", "notification", "July 2, 2027"),
        ("main", "camera_ready", "July 16, 2027"),
    ]


def test_final_submission_after_notification_is_camera_ready(countries):
    html = """<html><body><h2>Important Dates</h2><ul>
    <li>Paper submission deadline: March 1, 2027</li>
    <li>Acceptance notification: May 2, 2027</li>
    <li>Final submission deadline: May 20, 2027</li></ul></body></html>"""
    result = official.extract_page(html, "ABC", 2027, None, countries)
    assert by_type(result["milestones"])["camera_ready"]["at"] == "May 20, 2027"


def test_abstract_only_call_is_its_own_track(countries):
    # NER 2027: a 1-page abstract call closes after the 6-page paper
    # notification; it is not the abstract of the main papers.
    html = """<html><body><h4>Important Dates:</h4>
    <p>December 7th, 2026</p><p>Online paper submission opens</p>
    <p>March 15th, 2027</p><p>6-page paper submission deadline</p>
    <p>May 15th, 2027</p><p>6-page acceptance/rejection notification</p>
    <p>June 2nd, 2027</p><p>1-page abstract submission deadline</p>
    <p>June 2nd, 2027</p><p>Final 6-page paper submission deadline</p>
    <p>June 18th, 2027</p><p>1-page abstract acceptance/rejection notification</p>
    </body></html>"""
    result = official.extract_page(html, "NER", 2027, None, countries)
    assert tracked(result["milestones"]) == [
        ("main", "submission", "March 15th, 2027"),
        ("main", "notification", "May 15th, 2027"),
        ("main", "camera_ready", "June 2nd, 2027"),
        ("abstracts", "submission", "June 2nd, 2027"),
        ("abstracts", "notification", "June 18th, 2027"),
    ]


def test_dates_out_of_order_are_dropped(countries):
    html = """<html><body><h2>Important Dates</h2><ul>
    <li>Paper submission: March 1, 2027</li>
    <li>Notification of acceptance: February 1, 2027</li></ul></body></html>"""
    result = official.extract_page(html, "ABC", 2027, None, countries)
    assert tracked(result["milestones"]) == [("main", "submission", "March 1, 2027")]
    assert result["dropped"] == [{"track": "main", "type": "notification", "at": "February 1, 2027",
                                  "label": "Notification of acceptance"}]


ETLTC_PAGE = """<html><head><title>ETLTC 2027</title></head><body>
<h1>ETLTC Winter Conference Series 2027</h1>
<h2>Deadlines 2027</h2>
<p>Extended Abstract (500-800 words approx.) OR Full Paper Submission</p>
<ul><li>IST DEADLINE: 20th November 2026&#8203; (preferred for attendees travelling to Japan)</li></ul>
<p>We will NOT be able to accommodate any request for a visa invitation letter after 25th November.</p>
<ul><li>2ND DEADLINE: 22nd December 2026 30th December (Regular FINAL deadline for virtual and local presenters)</li>
<li>Acceptance/Rejection Notification (1st Deadline): 19th December 2026</li>
<li>Acceptance/Rejection Notification (2nd Deadline): 4th January 2027</li>
<li>FINAL Registration Deadline: 12th January 2027</li></ul>
<p>Conference: 25-30 January 2027</p>
<p>Full Paper Submission (Camera Ready):</p><p>1st March 2027</p>
</body></html>"""


def test_numbered_deadlines_are_cycles():
    """ETLTC numbers its deadlines: each one is a cycle with its notification."""
    from pipeline.adapters.official_pages import extract_page

    result = extract_page(ETLTC_PAGE, "ETLTC", 2027, "ETLTC Winter Conference Series 2027", countries=set())
    got = {(m["track"], m["type"]): (m["at"], m["previous"]) for m in result["milestones"]}
    assert got[("cycle 1", "submission")] == ("20th November 2026", [])
    assert got[("cycle 1", "notification")] == ("19th December 2026", [])
    # "22nd December 2026 30th December": the later day without a year is the new deadline.
    assert got[("cycle 2", "submission")] == ("30th December 2026", ["22nd December 2026"])
    assert got[("cycle 2", "notification")] == ("4th January 2027", [])
    assert ("main", "notification") not in got
    assert ("main", "submission") not in got
    assert got[("main", "camera_ready")][0] == "1st March 2027"
    assert result["dropped"] == []


def test_yearless_day_before_the_date_is_not_an_update():
    """An earlier day after a full date is something else, not a new deadline."""
    from pipeline.adapters.official_pages import find_dates, resolve_dates

    line = {"text": "Paper submission: 22nd December 2026 10th December", "struck": [False] * 60}
    found = find_dates(line)
    assert [item["text"] for item in found] == ["22nd December 2026"]
    current, previous = resolve_dates(line["text"], found)
    assert current["text"] == "22nd December 2026" and previous == []


def test_ordinal_day_is_not_a_cycle():
    """"1st March 2027" is a day, not the first cycle."""
    from pipeline.adapters.official_pages import read_label, round_track

    assert round_track("Camera-ready: 1st March 2027") is None
    assert round_track("Notification (2nd Deadline): 4th January 2027") == "cycle 2"
    assert read_label("2ND DEADLINE", "2ND DEADLINE: 22nd December 2026") == ("cycle 2", "submission", "2ND DEADLINE")
    assert read_label("Submission deadline (IST)", "Submission deadline (IST): 1 May 2027")[0] == "main"


CI2A_PAGE = """<html><head><title>CI2A 2027</title></head><body><h1>CI2A 2027</h1>
<h3>Important Dates</h3>
<div><a href="#"></a><h5>Full Paper Submission</h5><p>15 December, 2026</p></div>
<div><a href="#"></a><h5>Notification of Acceptance</h5><p>Upon Completion of the Review Process</p></div>
<div><h5>Camera Ready Submission</h5><p>On a rolling basis</p></div>
<div><h5>Conference Event</h5><p>19 - 21 March, 2027</p></div>
<p>Paper Submission</p>
</body></html>"""


def test_label_before_date_layout():
    """CI2A puts each label above its date: a date takes the label before it, not the next one."""
    result = official.extract_page(CI2A_PAGE, "CI2A", 2027, "CI2A", countries=set())
    assert [(m["track"], m["type"], m["at"], m["label"]) for m in result["milestones"]] == [
        ("main", "submission", "15 December, 2026", "Full Paper Submission")]
    assert result["when"] == "19 - 21 March, 2027"
    assert result["dropped"] == []


def test_date_before_label_layout():
    """A block that opens with a date keeps taking the label after each date."""
    page = """<html><body><h1>XYZ 2027</h1><h3>Important Dates</h3>
    <div><p>May 1, 2027</p><p>Paper submission</p></div>
    <div><p>June 1, 2027</p><p>Notification</p></div>
    <div><p>July 1, 2027</p><p>Camera-ready</p></div></body></html>"""
    result = official.extract_page(page, "XYZ", 2027, "XYZ", countries=set())
    assert [(m["type"], m["at"]) for m in result["milestones"]] == [
        ("submission", "May 1, 2027"), ("notification", "June 1, 2027"), ("camera_ready", "July 1, 2027")]


def test_second_run_on_one_day_keeps_records_it_did_not_read_again(tmp_path):
    path = tmp_path / "2026-12-15.jsonl"
    official.write_jsonl([
        {"source_id": "crypto-2027", "milestones": [{"type": "submission", "at": "2027-02-12"}]},
        {"source_id": "ci2a-2027", "milestones": [{"type": "notification", "at": "2026-12-15"}]},
    ], path)
    second_run = [{"source_id": "ci2a-2027", "milestones": [{"type": "submission", "at": "2026-12-15"}]},
                  {"source_id": "icse-2027", "milestones": []}]
    merged = {record["source_id"]: record for record in official.keep_earlier_records(second_run, path)}
    assert set(merged) == {"crypto-2027", "ci2a-2027", "icse-2027"}
    assert merged["ci2a-2027"]["milestones"][0]["type"] == "submission"


def test_first_run_of_a_day_writes_only_its_own_records(tmp_path):
    records = [{"source_id": "lak-2027"}]
    assert official.keep_earlier_records(records, tmp_path / "2026-12-16.jsonl") == records


def test_review_round_is_no_submission_cycle(countries):
    # CRYPTO 2027 has one paper deadline and an early "first round"
    # notification (reject notice) before the final one.
    items = [
        ("Feb 4, 2027", "Mandatory paper registration deadline"),
        ("Feb 11, 2027", "Submission deadline"),
        ("Mar 28, 2027", "First round notification"),
        ("May 7, 2027", "Final notification"),
        ("Jun 8, 2027", "Final versions due"),
    ]
    body = "".join(f"<li>{what}: {when}</li>" for when, what in items)
    html = f"<html><body><h2>Important Dates</h2><ul>{body}</ul></body></html>"
    result = official.extract_page(html, "CRYPTO", 2027, None, countries)
    assert {item["track"] for item in result["milestones"]} == {"main"}
    assert ("main", "notification", "May 7, 2027") in tracked(result["milestones"])
    assert [item["at"] for item in result["review_rounds"]] == ["Mar 28, 2027"]


def _dates_list(items):
    body = "".join(f"<li>{what}: {when}</li>" for when, what in items)
    return f"<html><body><h2>Important Dates</h2><ul>{body}</ul></body></html>"


def test_review_rounds_fill_what_main_lacks(countries):
    # SIGCSE 2027: one abstract deadline, then two review rounds that hold
    # the only notifications and camera-ready dates. The latest of each goes
    # to main, the first round is kept aside.
    html = _dates_list([
        ("Aug 1, 2026", "Abstract deadline"),
        ("Aug 8, 2026", "Paper deadline"),
        ("Sep 14, 2026", "Round 1 notification"),
        ("Nov 11, 2026", "Round 1 camera-ready"),
        ("Nov 9, 2026", "Round 2 notification"),
        ("Nov 30, 2026", "Round 2 camera-ready"),
    ])
    result = official.extract_page(html, "SIGCSE", 2027, None, countries)
    assert {item["track"] for item in result["milestones"]} == {"main"}
    got = {kind: at for _, kind, at in tracked(result["milestones"])}
    assert got["notification"] == "Nov 9, 2026"
    assert got["camera_ready"] == "Nov 30, 2026"
    assert sorted(item["at"] for item in result["review_rounds"]) == ["Nov 11, 2026", "Sep 14, 2026"]


def test_only_notification_of_a_review_round_moves_to_main(countries):
    # I2MTC 2027: the "1st Round Notification" is the only notification.
    html = _dates_list([
        ("Oct 30, 2026", "Paper submission deadline"),
        ("Jan 22, 2027", "1st Round Notification"),
        ("Feb 20, 2027", "Final paper submission"),
    ])
    result = official.extract_page(html, "I2MTC", 2027, None, countries)
    assert ("main", "notification", "Jan 22, 2027") in tracked(result["milestones"])
    assert {item["track"] for item in result["milestones"]} == {"main"}
    assert result["review_rounds"] == []


def test_review_rounds_reach_the_record_extra():
    result = {"dropped": [], "review_rounds": [{"at": "Mar 28, 2027", "type": "notification"}]}
    assert official.dropped_extra(result) == {"review_rounds": result["review_rounds"]}
    assert official.dropped_extra({"dropped": [], "review_rounds": []}) == {}


def test_review_round_replaces_a_main_date_out_of_order(countries):
    # I2MTC 2027: a stray "Accept/Reject Notification" before the paper
    # deadline breaks the order and is left out; the "1st Round
    # Notification" then is the notification.
    html = _dates_list([
        ("Nov 15, 2026", "Accept/Reject Notification"),
        ("Dec 18, 2026", "Paper submission deadline"),
        ("Jan 22, 2027", "1st Round Notification"),
        ("Mar 19, 2027", "Final paper submission"),
    ])
    result = official.extract_page(html, "I2MTC", 2027, None, countries)
    assert ("main", "notification", "Jan 22, 2027") in tracked(result["milestones"])
    assert [item["at"] for item in result["dropped"]] == ["Nov 15, 2026"]
    assert result["review_rounds"] == []


def test_parallel_run_keeps_the_request_cap():
    import time as clock

    class SlowClient(FakeClient):
        def get(self, url):
            clock.sleep(0.02)
            return super().get(url)

    series = [{"slug": "s%d" % index, "acronym": "S%d" % index, "name": "S", "kind": "national",
               "homepage": "https://s%d.example.vn/" % index} for index in range(30)]
    client = SlowClient({})
    official.run(client, date(2026, 12, 15), [], series, "2026-12-15T04:07:00Z", max_requests=7,
                 log=lambda line: None, workers=16)
    assert len(client.log) == 7


def test_time_budget_stops_cleanly_and_keeps_finished_sites():
    import time as clock

    html = "<html><body><h1>S0 2027</h1>Important dates<br>Paper submission: 1 March 2027</body></html>"
    series = [{"slug": "s%d" % index, "acronym": "S%d" % index, "name": "S", "kind": "national",
               "homepage": "https://s%d.example.vn/" % index} for index in range(5)]
    client = FakeClient({"https://s0.example.vn/": (200, html)})
    lines = []
    records, visits = official.run(client, date(2026, 12, 15), [], series, "2026-12-15T04:07:00Z",
                                   log=lines.append, workers=4, deadline=clock.monotonic() - 1)
    assert records == [] and visits == [] and client.log == []
    assert any(line.startswith("stop: time budget") for line in lines)
    records, _ = official.run(client, date(2026, 12, 15), [], series[:1], "2026-12-15T04:07:00Z",
                              log=lambda line: None, workers=4, deadline=clock.monotonic() + 60)
    assert [record["source_id"] for record in records] == ["s0-2027"]


def test_mentions_edition_by_edition_names():
    text = "Join us for the 2027 Annual Meeting in Chicago, August 6-10."
    assert not official.mentions_edition(text, "AOM", 2027)
    assert official.mentions_edition(text, "AOM", 2027, ["Annual Meeting"])
    assert official.mentions_edition("AERA Annual Meeting 2029 call for submissions", "AERA", 2029, ["Annual Meeting"])
    assert official.mentions_edition("Program of the 2028: Annual Convention", "APS", 2028, ["Annual Convention"])
    assert not official.mentions_edition("2026 Annual Meeting recordings", "AOM", 2027, ["Annual Meeting"])
    assert not official.mentions_edition("Annual Meetings 2027", "AOM", 2027, ["Annual Meeting"])


def test_edition_link_by_edition_names_same_site_only():
    links = [("https://www.othersociety.org/annual-meeting-2027", "2027 Annual Meeting"),
             ("https://meetings.aera.net/2027", "2027 Annual Meeting")]
    assert official.edition_link("https://www.aera.net/Events-Meetings/Annual-Meeting", links, "AERA", 2027,
                                 ["Annual Meeting"]) == "https://meetings.aera.net/2027"
    assert official.edition_link("https://www.aera.net/Events-Meetings/Annual-Meeting", links, "AERA", 2027) is None


def test_reference_targets_carry_topics_and_names():
    entry = {"acronym": "XYZS", "name": "XYZ Society Annual Meeting", "field": "economics",
             "homepage": "https://xyz.example.org/", "edition_names": ["Annual Meeting"], "topics": ["Economics"]}
    targets = official.reference_targets([entry], [], date(2027, 3, 1))
    assert targets and targets[0]["series"]["topics"] == ["Economics"]
    assert targets[0]["series"]["edition_names"] == ["Annual Meeting"]
    assert targets[0]["years"] == [2027, 2028]


def test_load_reference_reads_both_files():
    entries = official.load_reference()
    acronyms = {entry["acronym"] for entry in entries}
    assert {"NDSS", "AERA", "ASSA"} <= acronyms
    assert official.load_reference(official.SOCIAL_FILE)[0]["acronym"] == "ASSA"


def test_probe_picks_undated_series_from_a_dry_run_log():
    from pipeline.probe_sources import undated_slugs
    log = "\n".join([
        "aom-2027: https://aom.org/events/annual-meeting -> HTTP 200, found nothing",
        "veam: https://veam.org/ -> HTTP 200, no edition of [2027] named",
        "aps-2027: https://www.psychologicalscience.org/conventions -> HTTP 200, found important_dates",
        "sms: https://www.strategicmanagement.net/conferences/ -> HTTP 403",
        "earli-2027: https://earli.org/ -> HTTP 200, found place_title",
    ])
    assert undated_slugs(log) == {"aom", "veam", "earli"}


def test_edition_when_reads_prose_on_a_series_page():
    asa = "2027 Annual Meeting\nJoin us August 6–10, 2027 in downtown Chicago for the 122nd ASA Annual Meeting!"
    assert official.edition_when(asa, "ASA Annual Meeting", 2027, ["ASA Annual Meeting"]) == "August 6–10, 2027"
    spsp = "Annual Convention\nFebruary 11 - 13, 2027 — Philadelphia, PA\nSPSP 2027\nJoin us"
    assert official.edition_when(spsp, "SPSP", 2027) == "February 11 - 13, 2027"
    tesol = "Learn more about TESOL 2027\n2027\n15–18 March 2027"
    assert official.edition_when(tesol, "TESOL", 2027) == "15–18 March 2027"
    # A range of another event on the same page, or of another year, does not count.
    other = "Join us for the Summer Institute, July 6–9, 2027, in Boston.\nSPSP 2027"
    assert official.edition_when(other, "SPSP", 2027) is None
    assert official.edition_when("ASA Annual Meeting\nAugust 8–11, 2026", "ASA", 2027) is None


def test_edition_links_rank_key_dates_first_and_skip_news():
    links = [("https://www.aeaweb.org/news/assa-2027-joint-reception", "Join us"),
             ("https://www.aeaweb.org/conference/2027-housing-information", "ASSA 2027 Housing Information"),
             ("https://www.aeaweb.org/conference/2027-general-information", "ASSA 2027 General Information"),
             ("https://aom.org/annual-meeting/key-dates", "AOM 2027 Key Dates"),
             ("https://www.aeaweb.org/conference/2027/call-for-papers", "ASSA 2027 Call for Papers")]
    found = official.edition_links("https://www.aeaweb.org/conference/", links, "ASSA", 2027)
    assert found == ["https://www.aeaweb.org/conference/2027/call-for-papers",
                     "https://www.aeaweb.org/conference/2027-general-information"]
    assert official.edition_links("https://aom.org/events/annual-meeting", links, "AOM", 2027) == [
        "https://aom.org/annual-meeting/key-dates"]


ICCAIS_REFERENCE = [{"acronym": "ICCAIS", "field": "control", "homepage": "https://iccais.info/",
                     "name": "International Conference on Control, Automation and Information Sciences"}]
# Modelled on what iccais.info showed on 2026-12-17: the series page names the
# 2026 edition and links it, and the edition site gives the dates.
ICCAIS_SERIES = ('<html><head><title>International Conference on Control, Automation and Information Sciences'
                 ' - ICCAIS</title></head><body><ul><li><a href="https://iccais.info/2026">ICCAIS 2026</a>, hosted by'
                 ' Nippon Institute of Technology in Kita Kyushu, Japan during 23-26 November 2026, is in the'
                 ' preparation.</li><li>ICCAIS 2025, Jeju, Korea</li></ul></body></html>')
ICCAIS_EDITION = ('<html><head><title>The 15th International Conference on Control, Automation and Information'
                  ' Sciences</title></head><body><h1>ICCAIS 2026</h1><p>Nov. 22-25, 2026, Kita-Kyushu, Japan</p>'
                  '<h2>Important Dates</h2><ul><li>Full Paper Submission Due: Sep. 15, 2026</li>'
                  '<li>Notification of Review Result: Oct. 16, 2026</li></ul></body></html>')


def test_new_reference_series_reads_this_years_edition_late_in_the_year():
    # In December only the next year is read, but a series that the database
    # has never held is read for this year too, from the same page.
    targets = official.reference_targets(ICCAIS_REFERENCE, [], date(2026, 12, 17))
    assert [(item["url"], item["years"]) for item in targets] == [("https://iccais.info/", [2026, 2027])]
    held = [{"id": "iccais-2026", "acronym": "ICCAIS", "year": 2026, "start": "2026-11-22", "end": "2026-11-25",
             "name": ICCAIS_REFERENCE[0]["name"]}]
    targets = official.reference_targets(ICCAIS_REFERENCE, held, date(2026, 12, 17))
    assert [item["years"] for item in targets] == [[2027]]


def test_iccais_series_page_gives_the_2026_edition():
    client = FakeClient({"https://iccais.info/": (200, ICCAIS_SERIES),
                         "https://iccais.info/2026": (200, ICCAIS_EDITION)})
    records, _ = official.run(client, date(2026, 12, 17), [], [], "2026-12-17T08:00:00Z", max_requests=20,
                              log=lambda line: None, reference=ICCAIS_REFERENCE)
    assert len(records) == 1
    record = records[0]
    assert (record["acronym"], record["year"]) == ("ICCAIS", 2026)
    assert record["homepage"] == "https://iccais.info/2026"
    assert record["location"] == "Kita-Kyushu, Japan"
    assert record["when"] == "Nov. 22-25, 2026"
    assert [item["type"] for item in record["milestones"]][:1] == ["submission"]


# Modelled on ds2eldia.jp/iccais2026/ as read on 2026-12-17: the dates and the
# place follow the title on one line joined by "@", and a "What's NEW" list
# heads each news line with a date.
ICCAIS_SITE = '''<html><head><title>The 15th International Conference on Control, Automation and Information
Sciences</title></head><body>
<h1>The 15th International Conference on Control, Automation and Information Sciences (ICCAIS 2026)</h1>
<p>Nov.22-25, 2026 @ KitaKyushu, Japan</p>
<h2>What's NEW</h2>
<p>Sep. 29, 2026 : Dates of notification, final manuscript due, etc. have been updated.</p>
<h2>Important Dates</h2>
<ul><li>Aug. 19, 2026 : Call for Papers, Submission, and Plenary/Invited talk details have been updated.</li>
<li>July 22, 2026 : Call for Papers, Submission, Registration, and Sponsors have been updated.</li>
<li>Nov.22-25, 2026 : ICCAIS 2026, Kita-Kyushu, Japan.</li></ul>
</body></html>'''


def test_dates_and_place_after_the_title_joined_by_at(countries):
    result = official.extract_page(ICCAIS_SITE, "ICCAIS", 2026, ICCAIS_REFERENCE[0]["name"], countries)
    assert result["when"] == "Nov.22-25, 2026"
    assert result["location"] == "KitaKyushu, Japan"
    # The news lines say when the page changed: none is a deadline.
    assert result["milestones"] == []


@pytest.mark.parametrize("label, expected", [
    ("Call for Papers, Submission, and Plenary/Invited talk details have been updated", None),
    ("Call for Papers, Submission, Registration, and Sponsors have been updated", None),
    ("Important Dates has been updated.", None),
    ("Committee and some other typos have been upldated", None),
    ("Details are modified : Call for Contributions, Submission, Registration and Venue", None),
    ("Program is now updated", None),
    ("Submission deadline has been extended", "submission"),
    ("Paper submission deadline", "submission"),
])
def test_news_lines_are_no_deadlines(label, expected):
    assert official.milestone_type(label) == expected


def test_month_abbreviation_without_a_space():
    assert official._when_candidate("Nov.22-25, 2026 @ KitaKyushu, Japan", 2026) == "Nov.22-25, 2026"
    assert official.DATE_RE.search("Oct.31st, 2026: final manuscript due")
    assert official._when_candidate("No.22-25, 2026", 2026) is None


def _html(body):
    return f"<html><head><title>x</title></head><body>{body}</body></html>"


@pytest.mark.parametrize("body, acronym, year, expected, how", [
    # ATC: clock times and the days in the page header, no label.
    ("<div>08h00 - 17h00 (15 -17, October, 2026)</div><h2>Important dates</h2>"
     "<p>Manuscript submission: July 15, 2026</p>", "ATC", 2026, "15 -17, October, 2026", "when_page"),
    # A sentence about the event.
    ("<p>The 19th FAIR Conference (FAIR'2026) will be held on the campus on Thursday and Friday, "
     "October 8–9, 2026.</p>", "FAIR", 2026, "October 8–9, 2026", "when_page"),
    ("<p>Hội thảo VNICT 2026 sẽ được tổ chức tại Hà Nội vào các ngày 7 - 8 tháng 11 năm 2026.</p>",
     "VNICT", 2026, "ngày 7 - 8 tháng 11 năm 2026", "when_page"),
    ("<p>Hội thảo VNICT 2026 sẽ được tổ chức</p><p>tại Hà Nội vào các ngày 7 - 8 tháng 11 năm 2026.</p>",
     "VNICT", 2026, "ngày 7 - 8 tháng 11 năm 2026", "when_page"),
    # A label alone on its line, the days on the next.
    ("<div>CONFERENCE DATE</div><div>July 13-14, 2026</div><div>LOCATION</div>", "VEAM", 2026,
     "July 13-14, 2026", "when_labelled"),
    # Place and days in a banner above the title.
    ("<p>Hiroshima, Japan | August 23 - 25, 2027</p><h1>CCTA 2027</h1>", "CCTA", 2027,
     "August 23 - 25, 2027", "when_title"),
    ("<p>Tutorial proposals due February 14, 2027</p><h5>June 28 - July 2, 2027</h5>", "FUSION", 2027,
     "June 28 - July 2, 2027", "when_page"),
])
def test_event_dates_without_a_label_next_to_the_title(body, acronym, year, expected, how, countries):
    result = official.extract_page(_html(body), acronym, year, countries=countries)
    assert result["when"] == expected
    assert how in result["found"]


def test_page_with_several_bare_ranges_gives_no_event_dates(countries):
    body = "<p>June 1-2, 2027</p><p>June 28 - July 2, 2027</p>"
    assert official.extract_page(_html(body), "X", 2027, countries=countries)["when"] is None
