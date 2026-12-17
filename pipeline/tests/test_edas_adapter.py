"""Tests of the EDAS RSS adapter on descriptions copied from the real feed."""

from datetime import date

from pipeline.adapters import edas_rss


def test_titles_give_acronym_and_year():
    cases = {
        "ISPR'2026": ("ISPR", 2026, False),
        "ICCA 26": ("ICCA", 2026, False),
        "ICAIB2027": ("ICAIB", 2027, False),
        "2027 9th ISRITI": ("ISRITI", 2027, False),
        "IDEAHCI-27": ("IDEAHCI", 2027, False),
        "20th IEEE MCSoC-2027": ("IEEE MCSoC", 2027, False),
        "Non-IEEE IWSC'27": ("IWSC", 2027, True),
        "EuCAP 2027 - Test": ("EuCAP 2027 - Test", 2027, False),
    }
    for title, expected in cases.items():
        assert edas_rss.parse_title(title) == expected, title


def test_single_deadline_and_home_page():
    parsed = edas_rss.parse_description(
        "The 6th International Conference on Intelligent Systems and Pattern Recognition 2026 "
        "takes place in Istambul December 20-22, 2026. Papers can be registered until "
        "December 20, 2026. The conference home page is at https://ispr2026.sciencesconf.org/")
    assert parsed["location"] == "Istambul"
    assert parsed["when"] == "December 20-22, 2026"
    assert parsed["homepage"] == "https://ispr2026.sciencesconf.org/"
    # Registration open until the first day of the event is not a paper deadline.
    assert [(m["type"], m["track"], m["at"]) for m in parsed["milestones"]] == [
        ("other", "main", "December 20, 2026")]


def test_track_deadlines_and_day_first_dates():
    parsed = edas_rss.parse_description(
        "2027 IEEE International Conference on Blockchain and Cryptocurrency (ICBC) takes place "
        "in Toronto 31 May - 4 June 2027. The track registrations close between December 15, "
        "2026 and March 8, 2027. The conference home page is at https://icbc2027.ieee-icbc.org/")
    assert parsed["location"] == "Toronto"
    assert parsed["when"] == "31 May - 4 June 2027"
    assert [(m["track"], m["at"]) for m in parsed["milestones"]] == [
        ("earliest track", "December 15, 2026"), ("latest track", "March 8, 2027")]


def test_unknown_place_is_null():
    parsed = edas_rss.parse_description(
        "ICAIB takes place in unknown January 2, 2027. Papers can be registered until "
        "December 29, 2026. The conference home page is at https://example.org/a")
    assert parsed["location"] is None
    assert parsed["when"] == "January 2, 2027"


def test_rss_1_0_document():
    xml = (
        '<?xml version="1.0"?><rdf:RDF xmlns:rdf="https://www.w3.org/1999/02/22-rdf-syntax-ns#" '
        'xmlns="https://purl.org/rss/1.0/"><channel rdf:about="https://edas.info"><title>x</title></channel>'
        '<item rdf:about="https://acicst.example/"><title>ACICST 2027</title>'
        '<link>https://edas.info/newPaper.php?c=36063</link>'
        '<description>Arab Conference takes place in Muscat April 5-7, 2027. Papers can be '
        'registered until January 31, 2027. The conference home page is at https://acicst.example/</description>'
        '</item></rdf:RDF>')
    records = edas_rss.convert(xml, "2026-12-15T00:00:00Z")
    assert len(records) == 1
    record = records[0]
    assert record["source_id"] == "36063"
    assert (record["acronym"], record["year"]) == ("ACICST", 2027)
    assert record["homepage"] == "https://acicst.example/"
    assert record["milestones"][0]["type"] == "submission"


def test_registration_date_type():
    # Alone and well before the event: the paper deadline, as for most EDAS conferences.
    assert edas_rss.registration_type("January 31, 2027", "April 5-7, 2027", []) == "submission"
    assert edas_rss.registration_type("January 31, 2027", "5-7 April 2027", []) == "submission"
    # Next to a submission deadline: the abstract deadline.
    others = [{"type": "submission"}]
    assert edas_rss.registration_type("January 31, 2027", "April 5-7, 2027", others) == "abstract"
    # Within two weeks of the event: only how long EDAS stays open.
    assert edas_rss.registration_type("December 29, 2026", "January 2, 2027", []) == "other"
    assert edas_rss.registration_type("March 25, 2027", "31 March - 2 April 2027", []) == "other"
    # No year in the event dates: kept as the paper deadline.
    assert edas_rss.registration_type("January 31, 2027", "April 5-7", []) == "submission"
    assert edas_rss.first_day("31 May - 4 June 2027") == date(2027, 5, 31)


def test_placeholder_deadlines_are_dropped():
    parsed = edas_rss.parse_description(
        "The Example Conference 2027 takes place in Hanoi, Vietnam June 1-3, 2027. Papers can be registered until "
        "December 31, 2037.")
    assert parsed["milestones"] == []
    assert edas_rss.placeholder_date("Dec 31, 2037", date(2026, 12, 15))
    assert not edas_rss.placeholder_date("Mar 1, 2027", date(2026, 12, 15))


def test_journals_are_left_out():
    # EDAS also lists journals; IJCDS "takes place" in 2028 with track
    # registrations from 2022 to 2037, which is no conference.
    item = ('<item><title>{title}</title><link>https://edas.info/newPaper.php?c={cid}</link>'
            '<description>{description}</description></item>')
    xml = ('<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>'
           + item.format(title="IJCDS", cid=26939, description=(
               "Inter Journal of Computing and Digital Systems takes place in Bahrain December 29, 2028. "
               "The track registrations close between September 28, 2022 and December 31, 2037. "
               "The conference home page is at https://journal.uob.edu.bh/handle/123456789/12"))
           + item.format(title="SNCSJ", cid=1, description=(
               "SN Computer Science Journal by SPRINGER SPECIAL ISSUES takes place in Online December 1, 2027. "
               "The conference home page is at https://link.springer.com/journal/42979"))
           + item.format(title="JCSSE 2027", cid=2, description=(
               "International Joint Conference on Computer Science and Software Engineering takes place in "
               "Bangkok June 1-3, 2027. Papers can be registered until February 1, 2027. "
               "The conference home page is at https://jcsse.example/"))
           + "</channel></rss>")
    records = edas_rss.convert(xml, "2026-12-15T00:00:00Z")
    assert [record["acronym"] for record in records] == ["JCSSE"]
    assert edas_rss.is_journal("Journal of Robotics Research (JRR)", "The JRR", None)
    assert not edas_rss.is_journal("Conference on Journal Systems", "CJS 2027", None)


FEED = ('<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>'
        '<item><title>JCSSE 2027</title><link>https://edas.info/newPaper.php?c=2</link>'
        '<description>International Joint Conference on Computer Science and Software Engineering '
        'takes place in Bangkok June 1-3, 2027. Papers can be registered until February 1, 2027. '
        'The conference home page is at https://jcsse.example/</description></item>'
        '</channel></rss>')


def test_inbox_feed_is_kept_under_the_day_and_removed(tmp_path):
    inbox, rss_dir = tmp_path / "inbox", tmp_path / "rss"
    inbox.mkdir()
    (inbox / "README.md").write_text("how to upload\n")
    (inbox / "rssConferences.php.xml").write_text(FEED)
    kept, skipped = edas_rss.take_inbox(inbox, rss_dir, today=date(2026, 12, 17))
    assert kept == rss_dir / "2026-12-17.xml"
    assert kept.read_text() == FEED
    assert skipped == []
    assert sorted(p.name for p in inbox.iterdir()) == ["README.md"]
    target = edas_rss.convert_file(kept, out_dir=tmp_path)
    assert target.name == "2026-12-17.jsonl"
    assert target.read_text().count("\n") == 1


def test_wrong_upload_changes_nothing(tmp_path):
    inbox, rss_dir = tmp_path / "inbox", tmp_path / "rss"
    inbox.mkdir()
    rss_dir.mkdir()
    (rss_dir / "2026-12-17.xml").write_text(FEED)
    (inbox / "page.html").write_text("<html><body>Access denied</body></html>")
    (inbox / "empty.xml").write_text('<?xml version="1.0"?><rss version="2.0"><channel></channel></rss>')
    (inbox / "broken.xml").write_text("<rss><channel>")
    kept, skipped = edas_rss.take_inbox(inbox, rss_dir, today=date(2026, 12, 17))
    assert kept is None
    assert sorted(skipped) == ["broken.xml", "empty.xml", "page.html"]
    assert (rss_dir / "2026-12-17.xml").read_text() == FEED
    assert len(list(inbox.iterdir())) == 3


def test_empty_inbox_does_nothing(tmp_path):
    assert edas_rss.take_inbox(tmp_path / "missing", tmp_path / "rss") == (None, [])
    assert not (tmp_path / "rss").exists()
