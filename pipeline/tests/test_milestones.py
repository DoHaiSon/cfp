"""Milestones of one record: type from the label, one date per track and type."""

from pipeline.normalize.extract import classify_milestone, read_milestones

from .conftest import candidate


def dates(raw_milestones):
    return {(m["track"], m["type"]): m["at"][:10] for m in read_milestones({"milestones": raw_milestones}, False)
            if m["at"]}


def test_supplementary_and_withdrawal_are_not_the_paper_deadline():
    assert classify_milestone("Withdrawal deadline") == "other"
    assert classify_milestone("Supplementary material submission") == "other"
    assert classify_milestone("Paper submission deadline") == "submission"


def test_acl_withdrawal_and_commitment_do_not_replace_the_paper_deadline():
    # ai-deadlines acl25: the paper deadline is typed, the rest only labelled.
    got = dates([
        {"type": "submission", "label": "Paper submission deadline", "at": "2025-02-15 23:59:59", "timezone": "AoE"},
        {"label": "ARR commitment deadline", "at": "2025-04-20 23:59:59", "timezone": "AoE"},
        {"type": "notification", "label": "Author notification date", "at": "2025-05-15 23:59:59", "timezone": "AoE"},
        {"label": "Withdrawal deadline", "at": "2025-05-30 23:59:59", "timezone": "AoE"},
        {"type": "camera_ready", "label": "Camera-ready deadline", "at": "2025-05-30 23:59:59", "timezone": "AoE"},
    ])
    assert got[("main", "submission")] == "2025-02-15"
    assert got[("main", "notification")] == "2025-05-15"


def test_eccv_side_items_typed_as_submission_and_notification():
    # ai-deadlines eccv26 types workshop and tutorial items like the papers'.
    got = dates([
        {"type": "submission", "label": "Tutorial Proposal Submission", "at": "2026-02-15 23:59:59"},
        {"type": "submission", "label": "Workshop Proposal Submission", "at": "2026-02-27 23:59:59"},
        {"type": "submission", "label": "Paper Submission", "at": "2026-03-05 22:00:00"},
        {"type": "notification", "label": "Tutorial/Workshop Decisions", "at": "2026-04-12 20:00:00"},
        {"type": "submission", "label": "AI Art Submission", "at": "2026-06-14 23:59:59"},
        {"type": "notification", "label": "Final Decisions", "at": "2026-06-17 23:59:59"},
        {"type": "camera_ready", "label": "Camera Ready Deadline", "at": "2026-06-26 23:59:59"},
        {"type": "notification", "label": "AI Art Acceptance Notification", "at": "2026-06-29 23:59:59"},
    ])
    assert got[("main", "submission")] == "2026-03-05"
    assert got[("main", "notification")] == "2026-06-17"
    assert got[("main", "camera_ready")] == "2026-06-26"


def test_period_keeps_its_end_and_an_extended_date_wins():
    got = dates([
        {"type": "rebuttal", "label": "Rebuttal period start", "at": "2025-11-21"},
        {"type": "rebuttal", "label": "Rebuttal period end", "at": "2025-11-25"},
        {"type": "submission", "label": "Paper submission", "at": "2025-09-01"},
        {"type": "submission", "label": "Paper submission (extended)", "at": "2025-09-08"},
    ])
    assert got[("main", "rebuttal")] == "2025-11-25"
    assert got[("main", "submission")] == "2025-09-08"


def test_dates_of_one_record_are_not_extensions():
    """Two dates of one type in one record make no history entry."""
    from pipeline.normalize import history

    record = candidate(source="aideadlines", official=False, source_id="aaai27", title="AAAI 2027", year=2027,
                       milestones=[
                           {"type": "submission", "label": "Paper submission", "at": "2026-07-28 23:59:59"},
                           {"type": "submission", "label": "Supplementary material and code deadline",
                            "at": "2026-07-31 23:59:59"}])
    grouped = history.observations([record])
    line = history.timeline(grouped[("main", "submission")], "submission")
    assert line["current"]["at"].startswith("2026-07-28")
    assert line["history"] == [] and line["extended_count"] == 0


def test_rounds_in_separate_tracks_are_kept():
    got = dates([
        {"type": "submission", "label": "Submission", "track": "cycle 1", "at": "2026-10-14"},
        {"type": "submission", "label": "Submission", "track": "cycle 2", "at": "2027-04-07"},
    ])
    assert got == {("cycle 1", "submission"): "2026-10-14", ("cycle 2", "submission"): "2027-04-07"}


def test_a_clear_source_beats_a_record_with_several_dates():
    """SIGGRAPH 2026: ai-deadlines lists every program's deadline as a
    submission, ccfddl only the papers'. The single date wins."""
    from pipeline.normalize import history

    lists = candidate(source="aideadlines", official=False, source_id="siggraph26", title="SIGGRAPH 2026",
                      year=2026, fetched_at="2026-12-15T17:40:10Z", milestones=[
                          {"type": "submission", "label": "Art Papers deadline", "at": "2026-01-13 22:00:00"},
                          {"type": "submission", "label": "Technical Papers deadline", "at": "2026-01-22 22:00:00"},
                          {"type": "submission", "label": "Posters deadline", "at": "2026-04-21 22:00:00"}])
    single = candidate(source="ccfddl", official=False, source_id="siggraph26", title="SIGGRAPH 2026", year=2026,
                       fetched_at="2026-12-15T17:40:06Z",
                       milestones=[{"type": "submission", "label": "deadline", "at": "2026-01-22 22:00:00"}])
    assert lists["milestones"][0]["alternatives"]
    grouped = history.observations([lists, single])
    line = history.timeline(grouped[("main", "submission")], "submission")
    assert line["current"]["source"] == "ccfddl" and line["current"]["at"].startswith("2026-01-22")


def test_stored_changes_between_dates_of_one_record_are_dropped():
    from pipeline.normalize import history

    record = candidate(source="aideadlines", official=False, source_id="aaai27", title="AAAI 2027", year=2027,
                       milestones=[
                           {"type": "submission", "label": "Paper submission", "at": "2026-07-28 23:59:59"},
                           {"type": "submission", "label": "Supplementary material and code deadline",
                            "at": "2026-07-31 23:59:59"}])
    live = history.live_dates([record])
    fake = {"kind": "extended", "old": "2026-07-28T23:59:59-12:00", "new": "2026-07-31T23:59:59-12:00",
            "detected_at": "2026-12-15T16:31:13Z", "source": "aideadlines"}
    real = dict(fake, old="2026-07-20T23:59:59-12:00")
    other_source = dict(fake, source="ccfddl", kind="source_change")
    assert history.read_together(fake, live, "submission")
    assert not history.read_together(real, live, "submission")
    assert not history.read_together(other_source, live, "submission")


def test_stored_change_to_a_date_now_of_another_type_is_dropped():
    """The supplementary deadline is now ``other``, yet the record still
    lists it beside the paper deadline, so the stored step was never real."""
    from pipeline.normalize import history

    record = candidate(source="aideadlines", official=False, source_id="aaai27", title="AAAI 2027", year=2027,
                       milestones=[
                           {"type": "submission", "label": "Paper submission", "at": "2026-07-28 23:59:59"},
                           {"label": "Supplementary material and code deadline", "at": "2026-07-31 23:59:59"}])
    live = history.live_dates([record])
    fake = {"kind": "extended", "old": "2026-07-28T23:59:59-12:00", "new": "2026-07-31T23:59:59-12:00",
            "detected_at": "2026-12-15T16:31:13Z", "source": "aideadlines"}
    assert history.read_together(fake, live, "submission")
    assert not history.read_together(dict(fake, reported_by_source=True), live, "submission")


def test_stored_change_between_two_records_of_one_source_is_dropped():
    """EMNLP 2026: an older run had the demo track's deadline on the main
    track. ai-deadlines still lists both dates, in two records."""
    from pipeline.normalize import history

    main = candidate(source="aideadlines", official=False, source_id="emnlp26", title="EMNLP 2026", year=2026,
                     milestones=[{"type": "submission", "label": "Paper submission deadline",
                                  "at": "2026-05-25 23:59:59"}])
    demo = candidate(source="aideadlines", official=False, source_id="emnlp26sys", title="EMNLP 2026", year=2026,
                     milestones=[{"type": "submission", "label": "Paper submission deadline",
                                  "track": "system-demonstrations", "at": "2026-07-10 23:59:59"}])
    live = history.live_dates([main, demo])
    stale = {"kind": "moved_earlier", "old": "2026-05-25T23:59:59-12:00", "new": "2026-07-10T23:59:59-12:00",
             "detected_at": "2026-12-15T16:31:13Z", "source": "aideadlines"}
    assert history.read_together(stale, live, "submission")
    # A source that moved its deadline no longer lists the old date, and a
    # date of another type (an abstract deadline) does not count.
    abstract = candidate(source="aideadlines", official=False, source_id="emnlp26x", title="EMNLP 2026", year=2026,
                         milestones=[{"type": "abstract", "label": "Abstract", "at": "2026-05-18 23:59:59"}])
    assert not history.read_together(dict(stale, old="2026-05-18T23:59:59-12:00"),
                                      history.live_dates([main, demo, abstract]), "submission")
    assert not history.read_together(dict(stale, old="2026-05-18T23:59:59-12:00"), live, "submission")


def test_label_that_names_the_type_wins():
    # ai-deadlines eurographics27 types a revision deadline as camera-ready.
    got = dates([
        {"type": "notification", "label": "Conditional acceptance or rejection notification", "at": "2026-12-18"},
        {"type": "camera_ready", "label": "Revised version deadline", "at": "2027-01-26"},
        {"type": "notification", "label": "Final notification", "at": "2027-02-09"},
        {"type": "camera_ready", "label": "Camera-ready version due", "at": "2027-02-23"},
    ])
    assert got[("main", "camera_ready")] == "2027-02-23"
