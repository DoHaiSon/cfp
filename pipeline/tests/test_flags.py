"""Tests for flags (plan section 4.6)."""

from pipeline.normalize.flags import compute_flags, edition_base_year, is_placeholder


def flags(name="Conference", acronym="C", end=None, homepage=None, milestones=(), blocked=(), extra=(), year=2027):
    edition = {"name": name, "acronym": acronym, "year": year, "end": end, "homepage": homepage}
    return compute_flags(edition, list(milestones), list(blocked), extra)


def test_journal():
    assert "journal" in flags(name="IEEE Journal on Selected Areas in Communications Special Issue")
    assert "journal" in flags(name="IEEE Transactions on Signal Processing")


def test_test_listing():
    assert "test_or_mockup" in flags(name="Mockup conference for testing")
    assert "test_or_mockup" in flags(name="Intergalactic workshop of stamp collectors", extra=[r"\bintergalactic\b"])


def test_placeholder_does_not_flag_the_edition():
    """Placeholder dates are dropped as milestones in build, not flagged."""
    milestone = {"type": "submission", "at": "2037-12-31T23:59:00-12:00"}
    assert "placeholder_deadline" not in flags(milestones=[milestone])


def test_placeholder_judged_against_edition_and_fetch_year():
    at = "2037-12-31T23:59:00-12:00"
    assert is_placeholder(at, 2027, "2026-12-15T00:00:00Z")
    # A test listing for 2030 with a 2037 deadline: seven years after the
    # edition is not far by the edition alone, but the 2026 fetch is.
    assert is_placeholder(at, 2030, "2026-12-15T00:00:00Z")
    # A typo year far after both (dsa-2025 on WikiCFP gave 2033).
    assert is_placeholder("2033-02-15T23:59:00-12:00", 2025, "2026-12-15T17:54:17Z")
    # Real dates fall at most a year after the edition or the fetch.
    assert not is_placeholder("2028-01-15", 2027, "2026-12-15T00:00:00Z")
    assert not is_placeholder("2029-06-01", 2028, "2026-12-15T00:00:00Z")
    # The cutoff moves with the data: the same date is real for a 2036 edition.
    assert not is_placeholder(at, 2036, "2035-11-01T00:00:00Z")
    # Without a fetch date the edition year alone decides; with neither, no call.
    assert is_placeholder("2040-01-15", 2030)
    assert not is_placeholder("2040-01-15", None)
    assert not is_placeholder(None, 2027, "2026-12-15T00:00:00Z")


def test_edition_base_year():
    assert edition_base_year({"year": 2030, "end": "2031-01-02"}) == 2030
    assert edition_base_year({"year": None, "end": "2030-05-07"}) == 2030
    assert edition_base_year({"year": None, "end": None}) is None


def test_deadline_after_event():
    milestone = {"type": "submission", "at": "2027-06-01T23:59:00-12:00"}
    assert "deadline_after_event" in flags(end="2027-05-07", milestones=[milestone])
    assert "deadline_after_event" not in flags(end="2027-07-07", milestones=[milestone])


def test_untrusted_domain():
    assert "untrusted_domain" in flags(homepage="https://www.bad.example/cfp", blocked=["bad.example"])
    assert flags(homepage="https://good.example/") == []
