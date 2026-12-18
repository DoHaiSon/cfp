"""Tests for reminders about manually supplied source files."""

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from pipeline import manual_source_reminder as reminder


def dt(value):
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def test_calendar_month_freshness_including_february():
    now = dt("2028-03-31T12:00:00")
    assert reminder.month_before(now) == dt("2028-02-29T12:00:00")
    state = {
        "edas": {"updated_at": "2028-02-29T12:00:00+00:00"},
        "easychair": {"updated_at": "2028-02-29T11:59:59+00:00"},
    }
    assert reminder.stale_sources(state, now) == ["easychair"]


def test_push_tracks_only_uploaded_source_files(monkeypatch, tmp_path):
    state_path = tmp_path / "state.json"
    monkeypatch.setattr(reminder, "historical_updates", lambda: {})
    monkeypatch.setattr(reminder, "usable_source", lambda source, commit, path: True)
    monkeypatch.setattr(reminder, "git", lambda *args: (
        "data/inbox/easychair/EasyChair.html\0"
        "data/inbox/edas/README.md\0data/raw/edas/rss/feed.xml\0"
        "data/inbox/easychair/notes.txt\0"))
    state = reminder.record_updates("push", {"before": "old", "after": "new"},
                                    dt("2026-12-18T02:00:00"), state_path)
    assert set(state) == {"edas", "easychair"}
    assert state["easychair"]["commit"] == "new"
    assert json.loads(state_path.read_text()) == state
    assert reminder.source_for_path("data/inbox/edas/README.md") is None
    assert reminder.source_for_path("data/inbox/easychair/notes.txt") is None


def test_history_seeds_state_without_counting_bot_or_readme(monkeypatch):
    history = (
        "commit\tbot\t2026-12-18T01:00:00+00:00\tgithub-actions[bot]@users.noreply.github.com\0"
        "\ndata/raw/edas/rss/feed.xml\0"
        "commit\tdocs\t2026-12-17T01:00:00+00:00\tperson@example.org\0"
        "\ndata/inbox/easychair/README.md\0"
        "commit\tmanual\t2026-12-15T01:00:00+00:00\tperson@example.org\0"
        "\ndata/raw/edas/rss/feed.xml\0"
    )
    monkeypatch.setattr(reminder, "git", lambda *args: history)
    monkeypatch.setattr(reminder, "usable_source", lambda source, commit, path: True)
    assert reminder.historical_updates() == {
        "edas": {"commit": "manual", "updated_at": "2026-12-15T01:00:00+00:00"}}


def test_invalid_upload_does_not_count(monkeypatch):
    monkeypatch.setattr(reminder, "git", lambda *args: (
        "data/inbox/edas/bad.xml\0data/inbox/easychair/bad.html\0" if args[0] == "diff"
        else "<html>not a conference</html>"))
    assert reminder.changed_sources("old", "new") == set()


def test_real_git_upload_and_deletion(monkeypatch, tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "easychair" / "list.html"
    monkeypatch.chdir(tmp_path)

    def run(*args):
        return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()

    run("init", "-q")
    run("config", "user.name", "Test")
    run("config", "user.email", "test@example.org")
    run("commit", "--allow-empty", "-qm", "initial")
    before = run("rev-parse", "HEAD")
    page = tmp_path / "data/inbox/easychair/list.html"
    page.parent.mkdir(parents=True)
    page.write_text(fixture.read_text())
    run("add", str(page))
    run("commit", "-qm", "upload")
    after = run("rev-parse", "HEAD")
    assert reminder.changed_sources(before, after) == {"easychair"}
    assert reminder.historical_updates()["easychair"]["commit"] == after
    run("rm", "-q", str(page))
    run("commit", "-qm", "remove")
    assert reminder.changed_sources(after, run("rev-parse", "HEAD")) == set()


def test_issue_opens_monthly_and_closes_only_when_both_fresh(monkeypatch):
    now = dt("2026-12-18T02:15:00")
    state = {"easychair": {"updated_at": "2026-12-17T00:00:00+00:00"}}
    calls = []
    current = []

    def api(endpoint, method=None, body=None):
        if method is None:
            return current
        calls.append((endpoint, method, body))
        return {"number": 12}

    monkeypatch.setattr(reminder, "gh_api", api)
    reminder.sync_issue("owner/repo", state, now, create=False)
    assert not calls
    reminder.sync_issue("owner/repo", state, now, create=True)
    assert calls[-1][1] == "POST"
    assert "**EDAS**: needs an update" in calls[-1][2]["body"]
    current.append({"number": 12, "title": reminder.TITLE, "state": "open"})
    reminder.sync_issue("owner/repo", state, now, create=False)
    assert "state" not in calls[-1][2]
    state["edas"] = {"updated_at": "2026-12-18T02:16:00+00:00"}
    reminder.sync_issue("owner/repo", state, dt("2026-12-18T02:17:00"), create=False)
    assert calls[-1][2]["state"] == "closed"


def test_closed_reminder_reopens_only_at_monthly_check(monkeypatch):
    issue = {"number": 12, "title": reminder.TITLE, "state": "closed"}
    calls = []

    def api(endpoint, method=None, body=None):
        if method is None:
            return [issue] if "&page=1&" in endpoint else []
        calls.append((endpoint, method, body))
        return {"number": 12}

    monkeypatch.setattr(reminder, "gh_api", api)
    reminder.sync_issue("owner/repo", {}, dt("2027-01-18T02:15:00"), create=False)
    assert not calls
    reminder.sync_issue("owner/repo", {}, dt("2027-01-18T02:15:00"), create=True)
    assert calls[-1][1] == "PATCH"
    assert calls[-1][2]["state"] == "open"
