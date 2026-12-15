"""Tests for the choice of event dates (pipeline/normalize/event_dates.py)."""

from datetime import date

from pipeline.normalize import dates, event_dates
from pipeline.normalize.flags import compute_flags
from pipeline.tests.conftest import candidate


def record(source, source_id, official=False, fetched_at="2026-12-01T00:00:00Z", **fields):
    item = candidate(source=source, official=official, source_id=source_id, **fields)
    item["fetched_at"] = fetched_at
    return item


def test_check_rules():
    assert event_dates.check("2026-05-04", "2026-05-08", 2026) == (event_dates.IN_YEAR, None)
    assert event_dates.check("2025-05-04", "2025-05-08", 2026) == (None, "wrong_year")
    assert event_dates.check("2028-04-08", "2027-06-11", 2027) == (None, "end_before_start")
    assert event_dates.check("2023-01-07", "2023-03-07", 2023) == (None, "too_long")
    assert event_dates.check("2026-12-28", "2027-01-02", 2027) == (event_dates.EDGE_OF_YEAR, None)
    assert event_dates.check("2021-01-10", "2021-01-15", 2020) == (event_dates.EDGE_OF_YEAR, None)
    assert event_dates.check("2026-11-28", "2026-11-28", 2027) == (None, "wrong_year")
    assert event_dates.check("2028-02-01", "2028-02-03", 2027) == (None, "wrong_year")


def test_max_event_days_is_the_limit():
    start = date(2027, 7, 1)
    limit = date.fromordinal(start.toordinal() + event_dates.MAX_EVENT_DAYS)
    assert event_dates.check(start, limit, 2027)[0] == event_dates.IN_YEAR
    assert event_dates.check(start, date.fromordinal(limit.toordinal() + 1), 2027)[0] is None


def test_true_late_december_start_is_kept():
    cluster = [record("wikicfp", "1", acronym="BDAMI", year=2027, when="Dec 14, 2026 - Dec 17, 2026")]
    chosen = event_dates.choose(cluster, 2027)
    assert (chosen["start"], chosen["end"]) == ("2026-12-14", "2026-12-17")
    assert chosen["provenance"]["fit"] == event_dates.EDGE_OF_YEAR
    assert not chosen["dropped"]


def test_in_year_reading_beats_edge_of_year_reading():
    cluster = [
        record("wikicfp", "175600", acronym="TOCS", year=2024, when="Dec 15, 2023 - Dec 16, 2023",
               fetched_at="2026-12-02T00:00:00Z"),
        record("wikicfp", "181865", acronym="TOCS", year=2024, when="Dec 5, 2024 - Dec 7, 2024"),
    ]
    chosen = event_dates.choose(cluster, 2024)
    assert (chosen["start"], chosen["end"]) == ("2024-12-05", "2024-12-07")


def test_year_off_source_is_dropped_and_other_source_used():
    # aideadlines carried ICASSP 2025 dates under 2026, ccfddl only has text.
    cluster = [
        record("aideadlines", "icassp26", acronym="ICASSP", year=2026, start="2025-05-04", end="2025-05-08",
               fetched_at="2026-12-02T00:00:00Z"),
        record("ccfddl", "icassp26", acronym="ICASSP", year=2026, when="May 5-8, 2026"),
    ]
    chosen = event_dates.choose(cluster, 2026)
    assert (chosen["start"], chosen["end"]) == ("2026-05-05", "2026-05-08")
    assert chosen["provenance"]["ref"] == "ccfddl:icassp26"
    assert [entry["reason"] for entry in chosen["provenance"]["rejected"]] == ["wrong_year"]


def test_text_of_same_record_is_used_when_its_fields_are_wrong():
    cluster = [record("aideadlines", "icassp26", acronym="ICASSP", year=2026, start="2025-05-04", end="2025-05-08",
                      when="May 4-8, 2026")]
    chosen = event_dates.choose(cluster, 2026)
    assert (chosen["start"], chosen["end"]) == ("2026-05-04", "2026-05-08")
    assert chosen["provenance"]["origin"] == "text"


def test_end_before_start_is_dropped_and_flagged():
    cluster = [record("wikicfp", "200328", acronym="SCIA", year=2027, when="Apr 8, 2028 - Jun 11, 2027")]
    chosen = event_dates.choose(cluster, 2027)
    assert chosen["start"] is None and chosen["end"] is None
    assert chosen["dropped"]
    assert chosen["provenance"]["rejected"][0]["reason"] == "end_before_start"
    edition = {"name": "Scandinavian Conference on Image Analysis", "acronym": "SCIA", "end": None,
               "event_dates_dropped": chosen["dropped"]}
    assert compute_flags(edition, [], []) == ["event_dates_dropped"]


def test_official_source_is_preferred_among_plausible_readings():
    cluster = [
        record("wikicfp", "9", acronym="X", year=2027, when="Jun 2, 2027 - Jun 4, 2027",
               fetched_at="2026-12-09T00:00:00Z"),
        record("edas", "8", official=True, acronym="X", year=2027, start="2027-06-01", end="2027-06-03"),
    ]
    chosen = event_dates.choose(cluster, 2027)
    assert (chosen["start"], chosen["end"]) == ("2027-06-01", "2027-06-03")


def test_override_wins_over_sources():
    cluster = [record("wikicfp", "1", acronym="X", year=2027, when="Jun 2, 2027 - Jun 4, 2027")]
    chosen = event_dates.choose(cluster, 2027, {"start": "2027-06-10", "end": "2027-06-12"})
    assert (chosen["start"], chosen["end"]) == ("2027-06-10", "2027-06-12")
    assert chosen["provenance"]["origin"] == "override"
    dropped = [record("wikicfp", "2", acronym="X", year=2027, when="Feb 27, 2022 - Feb 28, 2022")]
    chosen = event_dates.choose(dropped, 2027, {"start": "2027-03-01"})
    assert (chosen["start"], chosen["end"]) == ("2027-03-01", "2027-03-01")
    assert not chosen["dropped"]


def test_no_dates_at_all_is_not_a_drop():
    chosen = event_dates.choose([record("wikicfp", "1", acronym="X", year=2027)], 2027)
    assert chosen["start"] is None and not chosen["dropped"]


def test_range_with_two_months_ends_in_the_second():
    assert dates.parse_range("May 31 and June 2-4, 2026") == (date(2026, 5, 31), date(2026, 6, 4))


def test_lone_date_at_edge_of_year_is_dropped():
    # OpenReview's venue start date is often the day submissions opened.
    cluster = [record("openreview", "wikimedia.org/Wiki_Workshop/2027", acronym="WW", year=2027, start="2026-12-14")]
    chosen = event_dates.choose(cluster, 2027)
    assert chosen["start"] is None and chosen["dropped"]
    assert event_dates.check("2026-12-14", "2026-12-14", 2027, lone=True) == (None, "wrong_year")


def test_full_range_beats_newer_lone_date():
    cluster = [
        record("openreview", "thecvf.com/CVPR/2027/Conference", acronym="CVPR", year=2027, start="2027-06-20",
               fetched_at="2026-12-15T17:00:00Z"),
        record("ccfddl", "cvpr27", acronym="CVPR", year=2027, when="June 20-25, 2027"),
    ]
    chosen = event_dates.choose(cluster, 2027)
    assert (chosen["start"], chosen["end"]) == ("2027-06-20", "2027-06-25")
    assert chosen["provenance"]["ref"] == "ccfddl:cvpr27" and not chosen["provenance"]["lone"]


def test_lone_date_is_used_when_nothing_else_is_plausible():
    cluster = [record("edas", "36049", official=True, acronym="BEAD", year=2027, when="January 26, 2027")]
    chosen = event_dates.choose(cluster, 2027)
    assert (chosen["start"], chosen["end"]) == ("2027-01-26", "2027-01-26")
    assert chosen["provenance"]["lone"]
