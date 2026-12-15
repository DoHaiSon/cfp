"""Tests of the converter for EasyChair pages saved from a browser."""

import json
from pathlib import Path

from pipeline.adapters import easychair_html as ec

FIXTURES = Path(__file__).parent / "fixtures" / "easychair"
NOW = "2027-01-05T03:00:00Z"


def by_id(records):
    return {record["source_id"]: record for record in records}


def test_list_rows_become_records():
    records = by_id(ec.convert((FIXTURES / "list.html").read_text(), "list.html", NOW))
    assert set(records) == {"sample2027", "demo-27"}
    sample = records["sample2027"]
    assert sample["schema"] == "cfp.raw/1"
    assert sample["source"] == "easychair"
    assert sample["source_url"] == "https://easychair.org/cfp/sample2027"
    assert (sample["acronym"], sample["year"]) == ("SAMPLE", 2027)
    assert sample["location"] == "Hanoi, Viet Nam"
    assert sample["start"] == "Jun 2, 2027"
    assert sample["milestones"][0]["type"] == "submission"
    assert sample["milestones"][0]["at"] == "Mar 1, 2027"
    assert sample["topics"] == ["machine learning", "wireless"]
    assert sample["extra"]["partial"] is True


def test_data_key_dates_win_over_text():
    demo = by_id(ec.convert((FIXTURES / "list.html").read_text(), "list.html", NOW))["demo-27"]
    assert demo["start"] == "2027-10-22"
    assert demo["milestones"][0]["at"] == "2027-05-10"
    assert (demo["acronym"], demo["year"]) == ("DEMO", 2027)


def test_single_page():
    records = ec.convert((FIXTURES / "one.html").read_text(), "one.html", NOW)
    assert len(records) == 1
    record = records[0]
    assert record["source_id"] == "sample2027"
    assert record["name"] == "Sample Conference on Testing"
    assert record["location"] == "Hanoi, Viet Nam"
    assert record["when"] == "June 2-4, 2027"
    assert record["homepage"] == "https://sample.example.org/2027/"
    assert record["extra"]["submission_link"].endswith("conf=sample2027")
    assert [(m["type"], m["at"]) for m in record["milestones"]] == [
        ("abstract", "February 20, 2027"), ("submission", "March 1, 2027")]
    assert record["extra"]["partial"] is False


def test_other_pages_give_nothing():
    assert ec.convert((FIXTURES / "not_easychair.html").read_text(), "x.html", NOW) == []


def test_split_date_place():
    assert ec.split_date_place("Chonburi, Thailand, March 30-April 2, 2027") == (
        "Chonburi, Thailand", "March 30-April 2, 2027")
    assert ec.split_date_place("Hanoi, Viet Nam, 2-4 June 2027") == ("Hanoi, Viet Nam", "2-4 June 2027")
    assert ec.split_date_place("Online") == ("Online", None)
    assert ec.split_date_place("June 2-4, 2027") == (None, "June 2-4, 2027")


def test_cfp_slug():
    assert ec.cfp_slug("/cfp/ICSPS2027") == "icsps2027"
    assert ec.cfp_slug("https://easychair.org/cfp/demo-27") == "demo-27"
    assert ec.cfp_slug("/cfp/topic?tid=401") is None
    assert ec.cfp_slug("/cfp/watchlist_add_x") is None
    assert ec.cfp_slug("https://example.org/cfp/x") is None


def test_run_merges_pages_and_earlier_uploads(tmp_path):
    out = tmp_path / "raw"
    path, counts = ec.run([FIXTURES / "list.html"], out, NOW)
    assert counts == {"list.html": 2}
    path, counts = ec.run([FIXTURES / "one.html"], out, NOW)
    assert path == out / "2027-01-05.jsonl"
    records = by_id(json.loads(line) for line in path.read_text().splitlines())
    assert set(records) == {"sample2027", "demo-27"}
    sample = records["sample2027"]
    assert sample["extra"]["partial"] is False
    assert sample["homepage"] == "https://sample.example.org/2027/"
    assert sample["start"] == "Jun 2, 2027"
    assert sample["topics"] == ["machine learning", "signal processing", "wireless"]
    assert [m["type"] for m in sample["milestones"]] == ["abstract", "submission"]
    assert sample["extra"]["saved_pages"] == ["list.html", "one.html"]


def test_main_removes_only_converted_pages(tmp_path, monkeypatch):
    inbox = tmp_path / "data" / "inbox" / "easychair"
    inbox.mkdir(parents=True)
    (inbox / "one.html").write_text((FIXTURES / "one.html").read_text())
    (inbox / "other.html").write_text((FIXTURES / "not_easychair.html").read_text())
    (inbox / "README.md").write_text("keep")
    monkeypatch.chdir(tmp_path)
    status = ec.main(["--inbox", "--remove", "--output", "data/raw/easychair"])
    assert status == 0
    assert sorted(p.name for p in inbox.iterdir()) == ["README.md", "other.html"]
    assert len(list((tmp_path / "data" / "raw" / "easychair").glob("*.jsonl"))) == 1


def test_records_pass_the_raw_schema():
    import jsonschema

    schema = json.loads((Path(__file__).parents[2] / "schemas" / "raw_record.schema.json").read_text())
    for name in ("list.html", "one.html"):
        for record in ec.convert((FIXTURES / name).read_text(), name, NOW):
            jsonschema.validate(record, schema)
