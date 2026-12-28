"""Tests of the EAI upcoming conferences adapter."""

import io
import json
import urllib.error
from email.message import Message

import jsonschema

from pipeline.adapters import eai
from pipeline.adapters.http import PoliteClient, write_jsonl
from pipeline.tests.conftest import REPO

SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))
SETTINGS = eai.load_config()
SMALL = dict(SETTINGS, min_conferences=1, min_delay_seconds=0)

LISTING_HTML = """
<!doctype html>
<html>
<body>
  <div class="elementor-element e-grid e-con-full e-con e-child">
    <h3 class="elementor-heading-title">13th EAI International Conference on Industrial Networks and Intelligent Systems (EAI INISCOM 2027)</h3>
    <ul class="elementor-icon-list-items">
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="far fa-calendar-alt"></i></span>
        <span class="elementor-icon-list-text">18-19 January 2027</span>
      </li>
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="fas fa-map-pin"></i></span>
        <span class="elementor-icon-list-text">Da Nang, Vietnam</span>
      </li>
    </ul>
    <a class="elementor-button" href="https://iniscom.eai-conferences.org/2027/"><span>Learn more</span></a>
  </div>

  <div class="elementor-element e-grid e-con-full e-con e-child">
    <h3 class="elementor-heading-title">1st EAI International Conference on Generative AI\u200b (GENAICOM)</h3>
    <ul class="elementor-icon-list-items">
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="far fa-calendar-alt"></i></span>
        <span class="elementor-icon-list-text">27 - 28 May 2027</span>
      </li>
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="fas fa-map-pin"></i></span>
        <span class="elementor-icon-list-text">Wrexham City, UK</span>
      </li>
    </ul>
    <a class="elementor-button" href="http://genaicom.eai-conferences.org/2027/"><span>Learn more</span></a>
  </div>

  <div class="elementor-element e-grid e-con-full e-con e-child elementor-hidden-desktop elementor-hidden-tablet elementor-hidden-mobile">
    <h3 class="elementor-heading-title">Retired Conference 2026 (EAI OLD 2026)</h3>
    <ul class="elementor-icon-list-items">
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="far fa-calendar-alt"></i></span>
        <span class="elementor-icon-list-text">1 - 2 January 2026</span>
      </li>
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="fas fa-map-pin"></i></span>
        <span class="elementor-icon-list-text">Nowhere</span>
      </li>
    </ul>
    <a class="elementor-button" href="https://old.eai-conferences.org/2026/"><span>Learn more</span></a>
  </div>

  <div class="elementor-element e-grid e-con-full e-con e-child">
    <h3 class="elementor-heading-title">Placeholder Conference 2027</h3>
    <ul class="elementor-icon-list-items">
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="far fa-calendar-alt"></i></span>
        <span class="elementor-icon-list-text">5 - 6 June 2027</span>
      </li>
    </ul>
    <a class="elementor-button" href="#"><span>Learn more</span></a>
  </div>

  <div class="elementor-element e-grid e-con-full e-con e-child">
    <h3 class="elementor-heading-title">19th EAI International Conference on Wireless Internet</h3>
    <ul class="elementor-icon-list-items">
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="far fa-calendar-alt"></i></span>
        <span class="elementor-icon-list-text">2 - 4 December 2026</span>
      </li>
      <li class="elementor-icon-list-item">
        <span class="elementor-icon-list-icon"><i class="fas fa-map-pin"></i></span>
        <span class="elementor-icon-list-text">Bratislava, Slovakia</span>
      </li>
    </ul>
    <a class="elementor-button" href="https://wicon.eai-conferences.org/2026/"><span>Learn more</span></a>
  </div>
</body>
</html>
"""

SINGLE_CYCLE_PAGE = """
<html>
<head><title>EAI WiCON 2026 – 19th EAI International Conference on Wireless Internet</title></head>
<body>
  <div class="elementor-divider__text">Important dates</div>
  <p><strong>Full Paper Submission deadline</strong><br>27 September 2026</p>
  <p>Submission closed</p>
  <p><strong>Notification deadline</strong><br>27 October 2026</p>
  <p><strong>Camera-ready deadline</strong><br>27 November 2026</p>
  <div class="elementor-hidden-desktop elementor-hidden-tablet elementor-hidden-mobile">
    <div class="elementor-divider__text">Poster Track</div>
    <p><strong>Full Paper Submission deadline</strong><br>10th July 2024</p>
    <p><strong>Notification deadline</strong><br>1st August 2024</p>
  </div>
</body>
</html>
"""

MULTI_CYCLE_PAGE = """
<html>
<head><title>EAI SecureComm 2027 – 23rd EAI International Conference</title></head>
<body>
  <div>Call for Workshop Proposals</div>
  <div>Submission Deadline: 31 December, 2026</div>
  <div class="elementor-divider__text">Important dates</div>
  <div class="elementor-divider__text">Cycle 1</div>
  <p>Full Paper Submission deadline</p>
  <p>1st February 2027</p>
  <p>Submission open</p>
  <p>Notification deadline</p>
  <p>15th March 2027</p>
  <p>Camera-ready deadline</p>
  <p>15th June 2027</p>
  <div class="elementor-divider__text">Cycle 2</div>
  <p>Full Paper Submission deadline</p>
  <p>15th April 2027</p>
  <p>Notification deadline</p>
  <p>1st June 2027</p>
  <p>Camera-ready deadline</p>
  <p>15th July 2027</p>
  <div class="elementor-hidden-desktop elementor-hidden-tablet elementor-hidden-mobile">
    <div class="elementor-divider__text">Late Track</div>
    <p>Full Paper Submission deadline</p>
    <p>10th July 2024</p>
  </div>
</body>
</html>
"""

ABSTRACT_AOE_PAGE = """
<html>
<head><title>EAI ValueTools 2027 – 20th EAI International Conference</title></head>
<body>
  <div>Important dates</div>
  <div>Deadlines are 23:59 Anywhere on Earth (UTC−12)</div>
  <p>Abstract submission deadline</p><p>2nd April, 2027</p>
  <p>Full paper submission deadline</p><p>9th April, 2027</p>
  <p>Notification deadline</p><p>11th June, 2027</p>
  <p>Camera-ready deadline</p><p>9th July, 2027</p>
</body>
</html>
"""

TBA_PAGE = """
<html>
<head><title>EAI DLI 2028 – 11th EAI International Conference</title></head>
<body>
  <div>Important dates</div>
  <p>Full Paper Submission deadline</p><p>TBA</p>
  <p>Notification deadline</p><p>TBA</p>
  <p>Camera-ready deadline</p><p>TBA</p>
</body>
</html>
"""


def test_parse_listing_skips_hidden_and_hash_links():
    cards = eai.parse_listing(LISTING_HTML)
    assert [c["source_id"] for c in cards] == ["iniscom-2027", "genaicom-2027", "wicon-2026"]

    iniscom = cards[0]
    assert iniscom["acronym"] == "INISCOM"
    assert iniscom["name"] == "13th EAI International Conference on Industrial Networks and Intelligent Systems"
    assert iniscom["year"] == 2027
    assert iniscom["when"] == "18-19 January 2027"
    assert iniscom["location"] == "Da Nang, Vietnam"
    assert iniscom["url"] == "https://iniscom.eai-conferences.org/2027/"

    genaicom = cards[1]
    assert genaicom["acronym"] == "GENAICOM"
    assert genaicom["name"] == "1st EAI International Conference on Generative AI"
    assert genaicom["url"] == "https://genaicom.eai-conferences.org/2027/"

    wicon = cards[2]
    assert wicon["acronym"] is None
    assert wicon["year"] == 2026


def test_normalize_url_handles_doubled_url():
    doubled = "https://iniscom.eai-conferences.org/2026/https://iniscom.eai-conferences.org/2026/"
    assert eai.normalize_url(doubled) == "https://iniscom.eai-conferences.org/2026/"


def test_parse_conference_page_single_cycle_ignores_hidden_2024():
    info = eai.parse_conference_page(SINGLE_CYCLE_PAGE)
    assert info["page_acronym"] == "WiCON"
    assert info["timezone"] is None
    assert [(m["track"], m["type"], m["at"]) for m in info["milestones"]] == [
        ("main", "submission", "27 September 2026"),
        ("main", "notification", "27 October 2026"),
        ("main", "camera_ready", "27 November 2026"),
    ]


def test_parse_conference_page_multi_cycle_and_ignores_workshop_and_hidden():
    info = eai.parse_conference_page(MULTI_CYCLE_PAGE)
    assert info["page_acronym"] == "SecureComm"
    assert [(m["track"], m["type"], m["at"]) for m in info["milestones"]] == [
        ("Cycle 1", "submission", "1st February 2027"),
        ("Cycle 1", "notification", "15th March 2027"),
        ("Cycle 1", "camera_ready", "15th June 2027"),
        ("Cycle 2", "submission", "15th April 2027"),
        ("Cycle 2", "notification", "1st June 2027"),
        ("Cycle 2", "camera_ready", "15th July 2027"),
    ]


def test_parse_conference_page_abstract_and_aoe():
    info = eai.parse_conference_page(ABSTRACT_AOE_PAGE)
    assert [(m["type"], m["at"], m["timezone"]) for m in info["milestones"]] == [
        ("abstract", "2nd April, 2027", "AoE"),
        ("submission", "9th April, 2027", "AoE"),
        ("notification", "11th June, 2027", "AoE"),
        ("camera_ready", "9th July, 2027", "AoE"),
    ]


def test_parse_conference_page_ignores_tba():
    info = eai.parse_conference_page(TBA_PAGE)
    assert info["page_acronym"] == "DLI"
    assert info["milestones"] == []


class FakeAnswer:
    def __init__(self, body, status=200):
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"
        self._body = body.encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def make_opener(pages):
    def opener(request, timeout=60):
        url = request.full_url
        if url.endswith("/robots.txt"):
            return FakeAnswer("User-agent: *\nAllow: /\n")
        if url not in pages:
            raise urllib.error.HTTPError(url, 404, "not found", Message(), io.BytesIO(b""))
        value = pages[url]
        if isinstance(value, int):
            raise urllib.error.HTTPError(url, value, f"HTTP {value}", Message(), io.BytesIO(b""))
        return FakeAnswer(value)

    return opener


def test_fetch_writes_valid_schema_and_survives_partial_page_failure(tmp_path):
    pages = {
        "https://eai.eu/upcoming-conferences/": LISTING_HTML,
        "https://iniscom.eai-conferences.org/2027/": ABSTRACT_AOE_PAGE,
        "https://genaicom.eai-conferences.org/2027/": 500,
        "https://wicon.eai-conferences.org/2026/": SINGLE_CYCLE_PAGE,
    }
    client = PoliteClient(cache_dir=None, min_delay=0, retries=0, sleep=lambda _: None, opener=make_opener(pages))
    result = eai.fetch(SMALL, client=client, out_root=tmp_path)
    assert result["error"] is None
    assert result["records"] == 3
    lines = [json.loads(line) for line in open(result["path"], encoding="utf-8")]
    assert len(lines) == 3
    for record in lines:
        jsonschema.validate(record, SCHEMA)
        assert record["source"] == "eai"
        assert record["publisher"] == "EAI"
    by_id = {r["source_id"]: r for r in lines}
    assert by_id["wicon-2026"]["acronym"] == "WiCON"
    assert len(by_id["wicon-2026"]["milestones"]) == 3
    assert by_id["genaicom-2027"]["milestones"] == []


def test_fetch_refuses_when_snapshot_shrinks_below_half(tmp_path):
    existing = tmp_path / "eai" / "2026-12-01.jsonl"
    fake_prev = [{"source": "eai", "source_id": f"c-{i}", "fetched_at": "2026-12-01T00:00:00Z"} for i in range(20)]
    write_jsonl(fake_prev, existing)

    pages = {
        "https://eai.eu/upcoming-conferences/": LISTING_HTML,
        "https://iniscom.eai-conferences.org/2027/": ABSTRACT_AOE_PAGE,
        "https://genaicom.eai-conferences.org/2027/": TBA_PAGE,
        "https://wicon.eai-conferences.org/2026/": SINGLE_CYCLE_PAGE,
    }
    client = PoliteClient(cache_dir=None, min_delay=0, retries=0, sleep=lambda _: None, opener=make_opener(pages))
    result = eai.fetch(SMALL, client=client, out_root=tmp_path)
    assert result["path"] is None
    assert "below 50%" in result["error"]


def test_fetch_preserves_previous_record_when_page_fails(tmp_path):
    prev_path = tmp_path / "eai" / "2026-12-01.jsonl"
    prev_records = [
        {
            "schema": "cfp.raw/1",
            "source": "eai",
            "source_id": "genaicom-2027",
            "fetched_at": "2026-12-01T00:00:00Z",
            "source_url": "https://genaicom.eai-conferences.org/2027/",
            "homepage": "https://genaicom.eai-conferences.org/2027/",
            "acronym": "GENAICOM",
            "year": 2027,
            "milestones": [
                {
                    "type": "submission",
                    "label": "Full Paper Submission deadline",
                    "track": "main",
                    "at": "1st March 2027",
                    "timezone": "AoE",
                    "status": None,
                    "previous": [],
                }
            ],
            "publisher": "EAI",
        },
        {
            "schema": "cfp.raw/1",
            "source": "eai",
            "source_id": "iniscom-2027",
            "fetched_at": "2026-12-01T00:00:00Z",
            "milestones": [],
        },
        {
            "schema": "cfp.raw/1",
            "source": "eai",
            "source_id": "wicon-2026",
            "fetched_at": "2026-12-01T00:00:00Z",
            "milestones": [],
        },
    ]
    write_jsonl(prev_records, prev_path)

    pages = {
        "https://eai.eu/upcoming-conferences/": LISTING_HTML,
        "https://iniscom.eai-conferences.org/2027/": ABSTRACT_AOE_PAGE,
        "https://genaicom.eai-conferences.org/2027/": 500,
        "https://wicon.eai-conferences.org/2026/": SINGLE_CYCLE_PAGE,
    }
    client = PoliteClient(cache_dir=None, min_delay=0, retries=0, sleep=lambda _: None, opener=make_opener(pages))
    result = eai.fetch(SMALL, client=client, out_root=tmp_path)
    assert result["error"] is None
    by_id = {r["source_id"]: r for r in (json.loads(line) for line in open(result["path"], encoding="utf-8"))}
    assert by_id["genaicom-2027"]["fetched_at"] == "2026-12-01T00:00:00Z"
    assert by_id["genaicom-2027"]["milestones"][0]["at"] == "1st March 2027"
    assert len(by_id["wicon-2026"]["milestones"]) == 3
    assert by_id["wicon-2026"]["fetched_at"] != "2026-12-01T00:00:00Z"

