"""Tests for flags (plan section 4.6)."""

from pipeline.normalize.flags import compute_flags


def flags(name="Conference", acronym="C", end=None, homepage=None, milestones=(), blocked=(), extra=()):
    edition = {"name": name, "acronym": acronym, "end": end, "homepage": homepage}
    return compute_flags(edition, list(milestones), list(blocked), extra)


def test_journal():
    assert "journal" in flags(name="IEEE Journal on Selected Areas in Communications Special Issue")
    assert "journal" in flags(name="IEEE Transactions on Signal Processing")


def test_test_listing():
    assert "test_or_mockup" in flags(name="Mockup conference for testing")
    assert "test_or_mockup" in flags(name="Intergalactic workshop of stamp collectors", extra=[r"\bintergalactic\b"])


def test_placeholder_deadline_2037():
    milestone = {"type": "submission", "at": "2037-12-31T23:59:00-12:00"}
    assert "placeholder_deadline" in flags(milestones=[milestone])


def test_deadline_after_event():
    milestone = {"type": "submission", "at": "2027-06-01T23:59:00-12:00"}
    assert "deadline_after_event" in flags(end="2027-05-07", milestones=[milestone])
    assert "deadline_after_event" not in flags(end="2027-07-07", milestones=[milestone])


def test_untrusted_domain():
    assert "untrusted_domain" in flags(homepage="https://www.bad.example/cfp", blocked=["bad.example"])
    assert flags(homepage="https://good.example/") == []
