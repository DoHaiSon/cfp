"""Review queue, Issue text and quality report (sections 4.7 and 4.8)."""

import json

from .text import short_hash

QUALITY_LIMITS = {
    "country_resolved": 0.90,
    "has_topic": 0.80,
    "ranking_joined": 0.95,
    "new_possible_duplicates": 20,
}
ISSUE_TITLE = "Data review queue"
ISSUE_ITEM_LIMIT = 80


def item(kind, key, summary, yaml_hint, **details):
    """Build one review queue entry.

    Parameters
    ----------
    kind
        Entry kind, for example ``country_ambiguous``.
    key
        Text that identifies the entry across runs, used for its id.
    summary
        One-line description for people.
    yaml_hint
        Override snippet a reviewer can paste into ``data/overrides/``.
    **details
        Other fields such as ``edition_id``, ``refs``, ``raw`` and
        ``suggestions``.

    Returns
    -------
    The entry dict with a stable ``id``.
    """
    entry = {"id": short_hash(kind + "|" + key, 12), "kind": kind, "summary": summary, "override_yaml": yaml_hint}
    entry.update(details)
    return entry


def mark_new(entries, previous_path):
    """Set ``new`` on entries that were not in the previous queue.

    Parameters
    ----------
    entries
        Queue entries of this run.
    previous_path
        Path to the previous ``queue.json``. A missing file makes every entry
        new.

    Returns
    -------
    The same list, changed in place.
    """
    previous_ids = set()
    try:
        with open(previous_path, encoding="utf-8") as handle:
            previous_ids = {entry["id"] for entry in json.load(handle).get("items", [])}
    except (OSError, ValueError, KeyError):
        previous_ids = set()
    for entry in entries:
        entry["new"] = entry["id"] not in previous_ids
    return entries


def ratio(part, whole):
    """Share of a whole, ``None`` when the whole is zero.

    Parameters
    ----------
    part
        Count of matching items.
    whole
        Count of all items.

    Returns
    -------
    A float between 0 and 1, or ``None``.
    """
    return part / whole if whole else None


def quality_metrics(editions, ranking_joined, ranking_eligible, new_duplicates):
    """The four numbers of section 4.8 and whether each passes.

    Parameters
    ----------
    editions
        Published edition dicts (index form).
    ranking_joined
        Number of eligible editions that got a ranking match.
    ranking_eligible
        Number of editions whose acronym appears in the newest ICORE table.
    new_duplicates
        Number of new ``possible_duplicate`` entries.

    Returns
    -------
    A list of dicts with ``key``, ``label``, ``value``, ``limit`` and ``ok``.
    """
    total = len(editions)
    resolved = sum(1 for edition in editions if edition["country"]["status"] == "resolved")
    with_topic = sum(1 for edition in editions if edition["topics"]["value"])
    metrics = [
        ("country_resolved", "Editions with a resolved country", ratio(resolved, total)),
        ("has_topic", "Editions with at least one topic", ratio(with_topic, total)),
        ("ranking_joined", "Editions joined to a ranking (series listed in ICORE only)",
         ratio(ranking_joined, ranking_eligible)),
    ]
    result = []
    for key, label, value in metrics:
        limit = QUALITY_LIMITS[key]
        result.append({"key": key, "label": label, "value": value, "limit": limit,
                       "ok": value is None or value >= limit, "kind": "share"})
    limit = QUALITY_LIMITS["new_possible_duplicates"]
    result.append({"key": "new_possible_duplicates", "label": "New possible duplicates", "value": new_duplicates,
                   "limit": limit, "ok": new_duplicates <= limit, "kind": "count"})
    return result


def format_metric(metric):
    """Readable value of one metric.

    Parameters
    ----------
    metric
        One entry of :func:`quality_metrics`.

    Returns
    -------
    A string such as ``93.1%`` or ``4``.
    """
    if metric["value"] is None:
        return "n/a"
    if metric["kind"] == "share":
        return f"{metric['value'] * 100:.1f}%"
    return str(metric["value"])


def quality_markdown(metrics, counts, generated_at):
    """The quality report written to ``quality.md`` and the job summary.

    Parameters
    ----------
    metrics
        Output of :func:`quality_metrics`.
    counts
        Dict of other counts to show, such as raw records and editions.
    generated_at
        ISO time of the run.

    Returns
    -------
    Markdown text.
    """
    warn = [metric for metric in metrics if not metric["ok"]]
    lines = [f"# Data quality ({generated_at})", ""]
    if warn:
        lines += ["> [!WARNING]", "> " + ", ".join(metric["label"] for metric in warn) + " crossed the limit.", ""]
    lines += ["| Metric | Value | Warning when |", "|---|---|---|"]
    for metric in metrics:
        limit = f"under {metric['limit'] * 100:.0f}%" if metric["kind"] == "share" else f"over {metric['limit']}"
        mark = "" if metric["ok"] else " ⚠️"
        lines.append(f"| {metric['label']} | {format_metric(metric)}{mark} | {limit} |")
    lines += ["", "| Count | Value |", "|---|---|"]
    for label, value in counts.items():
        lines.append(f"| {label} | {value} |")
    return "\n".join(lines) + "\n"


def issue_markdown(entries, metrics, generated_at, run_url=None):
    """Body of the single "Data review queue" Issue.

    Parameters
    ----------
    entries
        Queue entries with ``new`` set.
    metrics
        Output of :func:`quality_metrics`.
    generated_at
        ISO time of the run.
    run_url
        Link to the workflow run, if known.

    Returns
    -------
    Markdown text, kept under GitHub's size limit by listing at most 80 new
    entries.
    """
    new_entries = [entry for entry in entries if entry.get("new")]
    warn = [metric for metric in metrics if not metric["ok"]]
    lines = [f"Updated {generated_at}." + (f" [Workflow run]({run_url})" if run_url else ""), ""]
    if warn:
        lines += ["> [!WARNING]", "> Quality limits crossed: " + ", ".join(
            f"{metric['label']} ({format_metric(metric)})" for metric in warn), ""]
    lines += [f"**{len(entries)}** entries in the queue, **{len(new_entries)}** new since the last run. "
              "The full list is in `data/review/queue.json`.", "",
              "To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. "
              "The next run applies it and the entry leaves the queue.", ""]
    by_kind = {}
    for entry in new_entries:
        by_kind.setdefault(entry["kind"], []).append(entry)
    shown = 0
    for kind in sorted(by_kind):
        lines += [f"### {kind.replace('_', ' ').capitalize()} ({len(by_kind[kind])} new)", ""]
        for entry in by_kind[kind]:
            if shown >= ISSUE_ITEM_LIMIT:
                break
            lines += [f"- {entry['summary']}", "", "  ```yaml"]
            lines += ["  " + line for line in entry["override_yaml"].splitlines()]
            lines += ["  ```", ""]
            shown += 1
    if len(new_entries) > shown:
        lines.append(f"…and {len(new_entries) - shown} more new entries in `data/review/queue.json`.")
    return "\n".join(lines) + "\n"
