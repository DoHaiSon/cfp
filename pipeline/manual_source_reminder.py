"""Track manual source uploads and maintain their monthly reminder issue."""

import argparse
import calendar
import json
import os
import subprocess
import xml.etree.ElementTree as ElementTree
from datetime import datetime, timezone
from pathlib import Path

from pipeline.adapters.http import write_atomic

STATE = Path("data/state/manual_source_updates.json")
TITLE = "Update EDAS and EasyChair source files"
SOURCES = ("edas", "easychair")
PATHS = ("data/inbox/edas", "data/raw/edas/rss", "data/inbox/easychair")


def source_for_path(path):
    """Identify a manually supplied source file, excluding documentation."""
    path = Path(path)
    if path.name.startswith(".") or path.name.lower() == "readme.md":
        return None
    if path.parent == Path("data/inbox/easychair") and path.suffix.lower() in (".html", ".htm"):
        return "easychair"
    if path.parent == Path("data/inbox/edas"):
        return "edas"
    if path.parent == Path("data/raw/edas/rss") and path.suffix.lower() == ".xml":
        return "edas"
    return None


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def usable_source(source, commit, path):
    """Only count files the existing source converters can actually read."""
    text = git("show", f"{commit}:{path}")
    if source == "easychair":
        from pipeline.adapters import easychair_html

        records = easychair_html.convert(text, Path(path).name, "2000-01-01T00:00:00Z")
    else:
        from pipeline.adapters import edas_rss

        try:
            records = edas_rss.convert(text, "2000-01-01T00:00:00Z")
        except (ElementTree.ParseError, ValueError) as error:
            print(f"::warning::{path}: invalid EDAS feed ({error}); not counted as an update")
            return False
    if not records:
        print(f"::warning::{path}: no conference records; not counted as an update")
    return bool(records)


def historical_updates():
    """Seed state from the latest non-bot source commits before this workflow."""
    output = git("log", "-z", "--format=commit%x09%H%x09%cI%x09%ce", "--name-only",
                 "--diff-filter=AM", "--no-renames", "--", *PATHS)
    updates = {}
    commit = None
    for line in output.split("\0"):
        line = line.removeprefix("\n")
        if line.startswith("commit\t"):
            _, sha, at, email = line.split("\t", 3)
            commit = None if "[bot]" in email.lower() else {"commit": sha, "updated_at": at}
        elif line and commit:
            source = source_for_path(line)
            if source and source not in updates and usable_source(source, commit["commit"], line):
                updates[source] = commit
    return updates


def changed_sources(before, after):
    """Find source files added or modified by a push, not deletions."""
    if set(before) == {"0"}:
        paths = git("diff-tree", "--root", "--no-commit-id", "--name-only", "-z", "-r",
                    "--diff-filter=AM", "--no-renames", after, "--", *PATHS)
    else:
        paths = git("diff", "--name-only", "-z", "--diff-filter=AM", "--no-renames",
                    before, after, "--", *PATHS)
    found = set()
    for path in paths.split("\0"):
        source = source_for_path(path) if path else None
        if source and source not in found and usable_source(source, after, path):
            found.add(source)
    return found


def record_updates(event_name, event, now, state_path=STATE):
    """Persist upload timestamps; GitHub push runs supply actual push events."""
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    for source, item in historical_updates().items():
        existing = state.get(source, {}).get("updated_at")
        if not existing or datetime.fromisoformat(item["updated_at"]) > datetime.fromisoformat(existing):
            state[source] = item
    if event_name == "push":
        for source in changed_sources(event["before"], event["after"]):
            state[source] = {"commit": event["after"], "updated_at": now.isoformat()}
    text = json.dumps(state, indent=2, sort_keys=True) + "\n"
    if not state_path.exists() or state_path.read_text(encoding="utf-8") != text:
        write_atomic(state_path, text)
    return state


def month_before(now):
    """Same time in the previous calendar month, clamped to its last day."""
    year = now.year - (now.month == 1)
    month = 12 if now.month == 1 else now.month - 1
    return now.replace(year=year, month=month, day=min(now.day, calendar.monthrange(year, month)[1]))


def stale_sources(state, now):
    cutoff = month_before(now)
    stale = []
    for source in SOURCES:
        updated = state.get(source, {}).get("updated_at")
        if not updated or datetime.fromisoformat(updated.replace("Z", "+00:00")) < cutoff:
            stale.append(source)
    return stale


def gh_api(endpoint, method=None, body=None):
    command = ["gh", "api"]
    if method:
        command += ["--method", method]
    command.append(endpoint)
    if body is not None:
        command += ["--input", "-"]
    result = subprocess.run(command, input=json.dumps(body) if body is not None else None,
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def reminder_issue(repo):
    """Find the existing bot-created reminder, if any."""
    page = 1
    closed = None
    while True:
        issues = gh_api(f"repos/{repo}/issues?state=all&per_page=100&page={page}&creator=app%2Fgithub-actions")
        if not issues:
            return closed
        for issue in issues:
            if issue["title"] != TITLE or "pull_request" in issue:
                continue
            if issue["state"] == "open":
                return issue
            if closed is None:
                closed = issue
        page += 1


def issue_body(state, stale):
    lines = ["Please update the saved source files at least once a month.", ""]
    for source in SOURCES:
        updated = state.get(source, {}).get("updated_at", "not recorded")
        status = "needs an update" if source in stale else "up to date"
        lines.append(f"- **{source.upper()}**: {status}; last upload: {updated}")
    lines += ["", "Upload EasyChair HTML to `data/inbox/easychair/` and EDAS RSS to "
              "`data/inbox/edas/` or `data/raw/edas/rss/`.",
              "The issue closes when both sources have been updated within the last calendar month."]
    return "\n".join(lines)


def sync_issue(repo, state, now, create):
    stale = stale_sources(state, now)
    issue = reminder_issue(repo)
    if not stale:
        if issue and issue["state"] == "open":
            gh_api(f"repos/{repo}/issues/{issue['number']}", "PATCH",
                   {"state": "closed", "body": issue_body(state, stale)})
            print(f"Closed reminder #{issue['number']}")
        else:
            print("Both sources are up to date; no open reminder")
    elif issue and issue["state"] == "open":
        gh_api(f"repos/{repo}/issues/{issue['number']}", "PATCH", {"body": issue_body(state, stale)})
        print(f"Updated reminder #{issue['number']}")
    elif create:
        body = {"title": TITLE, "body": issue_body(state, stale)}
        if issue:
            body["state"] = "open"
            result = gh_api(f"repos/{repo}/issues/{issue['number']}", "PATCH", body)
        else:
            result = gh_api(f"repos/{repo}/issues", "POST", body)
        print(f"Opened reminder #{result['number']}")
    else:
        print("Sources are stale; reminders are opened at the monthly check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("record", "sync"))
    args = parser.parse_args()
    event_name = os.environ["GITHUB_EVENT_NAME"]
    now = datetime.now(timezone.utc)
    if args.action == "record":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        record_updates(event_name, event, now)
    else:
        state = json.loads(STATE.read_text(encoding="utf-8"))
        sync_issue(os.environ["GITHUB_REPOSITORY"], state, now, event_name != "push")


if __name__ == "__main__":
    main()
