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
        Override snippet, kept in ``queue.json`` only as a record of what
        the rule could not decide. The Issue text does not show it.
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


# One plain line per queue kind for the Issue, and the pipeline file whose rule
# decides that kind. Entries are never fixed one by one: a better rule in that
# file clears every entry it covers on the next weekly run.
KIND_INFO = {
    "source_topic_unmapped": ("A topic label from a source matches no topic of ours",
                              "data/taxonomy/source_topic_map.yaml, pipeline/normalize/topics.py"),
    "topics_unknown": ("No topic could be read for the event", "pipeline/normalize/topics.py"),
    "country_unknown": ("No country could be read from the location", "pipeline/normalize/country.py"),
    "country_ambiguous": ("The location fits more than one country", "pipeline/normalize/country.py"),
    "possible_duplicate": ("Two records may be the same event, but the signals are weak",
                           "pipeline/normalize/dedupe.py"),
    "rank_ambiguous": ("A series matches more than one row of a ranking table", "pipeline/normalize/ranking.py"),
    "publisher_ambiguous": ("The event names more than one publisher", "pipeline/normalize/build.py"),
    "event_dates_dropped": ("The event dates read from the sources were not plausible",
                            "pipeline/normalize/event_dates.py"),
    "milestone_dropped": ("A deadline was a far-future placeholder and was left out",
                          "pipeline/normalize/flags.py"),
    "unparsed_record": ("A source record has no acronym or year", "pipeline/normalize/extract.py, the source adapter"),
    "override_error": ("An existing file in data/overrides/ could not be read", "data/overrides/"),
    "raw_line_error": ("A line of raw source data could not be read", "the source adapter in pipeline/adapters/"),
}
ISSUE_EXAMPLES_PER_KIND = 3


def kind_label(kind):
    """Readable name of a queue kind, such as ``Country unknown``."""
    return kind.replace("_", " ").capitalize()


def kind_summary(entries):
    """Counts per queue kind, largest first.

    Parameters
    ----------
    entries
        Queue entries with ``new`` set.

    Returns
    -------
    A list of dicts with ``kind``, ``count``, ``new`` and ``examples`` (at most
    :data:`ISSUE_EXAMPLES_PER_KIND` entries, new ones first).
    """
    by_kind = {}
    for entry in entries:
        by_kind.setdefault(entry["kind"], []).append(entry)
    rows = []
    for kind, group in by_kind.items():
        ordered = sorted(group, key=lambda entry: (not entry.get("new"), entry["summary"]))
        rows.append({"kind": kind, "count": len(group), "new": sum(1 for entry in group if entry.get("new")),
                     "examples": ordered[:ISSUE_EXAMPLES_PER_KIND]})
    rows.sort(key=lambda row: (-row["count"], row["kind"]))
    return rows


def issue_markdown(entries, metrics, generated_at, run_url=None):
    """Body of the single "Data review queue" Issue.

    The Issue is a short summary, not a work list: a table of counts by kind,
    the quality limits that were crossed and a few examples of each kind. Every
    fix goes into the pipeline code, so the text names the file whose rule
    decides each kind and gives no override snippets. The full list, with its
    ``override_yaml`` fields, stays in ``data/review/queue.json``.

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
    Markdown text, a few kilobytes whatever the size of the queue.
    """
    new_count = sum(1 for entry in entries if entry.get("new"))
    warn = [metric for metric in metrics if not metric["ok"]]
    lines = [f"Updated {generated_at}." + (f" [Workflow run]({run_url})" if run_url else ""), ""]
    if warn:
        lines += ["> [!WARNING]", "> Quality limits crossed:"]
        for metric in warn:
            limit = (f"under {metric['limit'] * 100:.0f}%" if metric["kind"] == "share"
                     else f"over {metric['limit']}")
            lines.append(f"> - {metric['label']}: {format_metric(metric)} (warning when {limit})")
        lines.append("")
    if not entries:
        lines += ["The review queue is empty.", ""]
        return "\n".join(lines) + "\n"
    rows = kind_summary(entries)
    lines += [f"**{len(entries)}** cases the pipeline could not decide on its own, **{new_count}** new since "
              "the last run.", "",
              "They are not fixed one by one. Each kind below comes from one rule in the pipeline, and "
              "improving that rule clears every case it covers on the next weekly run. "
              "The full list is in `data/review/queue.json`.", "",
              "| Kind | Cases | New | What it means | Rule in |", "|---|---:|---:|---|---|"]
    for row in rows:
        meaning, where = KIND_INFO.get(row["kind"], ("", ""))
        where_text = ", ".join(f"`{part}`" if "/" in part and " " not in part else part
                               for part in (piece.strip() for piece in where.split(",") if piece.strip()))
        lines.append(f"| {kind_label(row['kind'])} | {row['count']} | {row['new']} | {meaning} | {where_text} |")
    lines += ["", "<details><summary>A few examples of each kind</summary>", ""]
    for row in rows:
        lines += [f"**{kind_label(row['kind'])}**", ""]
        for entry in row["examples"]:
            mark = " (new)" if entry.get("new") else ""
            lines.append(f"- {entry['summary']}{mark}")
        if row["count"] > len(row["examples"]):
            lines.append(f"- …and {row['count'] - len(row['examples'])} more")
        lines.append("")
    lines += ["</details>", ""]
    return "\n".join(lines) + "\n"
