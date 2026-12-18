"""Tests for date and deadline parsing."""

from datetime import date

from pipeline.normalize import dates


def test_date_only_deadline_is_aoe_with_time_assumed():
    result = dates.parse_deadline("Sep 17, 2026")
    assert result == {"at": "2026-09-17T23:59:00-12:00", "time_assumed": True, "zone_assumed": False}


def test_iso_deadline_with_offset_is_kept():
    result = dates.parse_deadline("2026-09-23T23:59:00-12:00")
    assert result["at"] == "2026-09-23T23:59:00-12:00"
    assert not result["time_assumed"] and not result["zone_assumed"]


def test_iso_date_with_aoe_word():
    assert dates.parse_deadline("2027-02-01 23:59 AoE")["at"] == "2027-02-01T23:59:00-12:00"


def test_named_zone_and_pm():
    assert dates.parse_deadline("23/09/2026 11:59 pm PST")["at"] == "2026-09-23T23:59:00-08:00"


def test_time_without_zone_is_aoe_and_marked():
    result = dates.parse_deadline("2026-10-01 17:00")
    assert result["at"] == "2026-10-01T17:00:00-12:00"
    assert result["zone_assumed"]


def test_unreadable_deadline():
    assert dates.parse_deadline("sometime soon") is None


def test_ranges():
    assert dates.parse_range("June 10-13, 2026") == (date(2026, 6, 10), date(2026, 6, 13))
    assert dates.parse_range("August 30 - September 3, 2027") == (date(2027, 8, 30), date(2027, 9, 3))
    assert dates.parse_range("16 - 21 May 2027") == (date(2027, 5, 16), date(2027, 5, 21))
    assert dates.parse_range("Dec 30, 2026 - Jan 2, 2027") == (date(2026, 12, 30), date(2027, 1, 2))
    assert dates.parse_range("2027-02-01") == (date(2027, 2, 1), date(2027, 2, 1))
    assert dates.parse_range("2027-02-01 - 2027-02-03") == (date(2027, 2, 1), date(2027, 2, 3))
    assert dates.parse_range("to be announced") == (None, None)


def test_vietnamese_dates():
    assert dates.parse_range("ngày 7 - 8 tháng 11 năm 2026") == (date(2026, 11, 7), date(2026, 11, 8))
    assert dates.parse_date("ngày 8 tháng 11, 2026") == date(2026, 11, 8)
    assert dates.parse_range("15 -17, October, 2026") == (date(2026, 10, 15), date(2026, 10, 17))
