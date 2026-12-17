"""The "Data review queue" Issue text: a short summary, never a work list."""

from pipeline.normalize import review


def entry(kind, key, new=False):
    item = review.item(kind, key, f"{kind} {key}", f"- edition: {key}\n  country: ", edition_id=key)
    item["new"] = new
    return item


def metric(ok=True):
    return {"key": "ranking_joined", "label": "Editions joined to a ranking", "value": 0.9 if not ok else 0.99,
            "limit": 0.95, "ok": ok, "kind": "share"}


def test_summary_table_counts_by_kind_largest_first():
    entries = ([entry("country_unknown", f"c{i}", new=i < 2) for i in range(5)]
               + [entry("topics_unknown", f"t{i}") for i in range(12)])
    text = review.issue_markdown(entries, [metric()], "2026-12-17T00:00:00Z")
    assert "**17** cases" in text and "**2** new" in text
    assert "| Topics unknown | 12 | 0 | No topic could be read for the event | `pipeline/normalize/topics.py` |" in text
    assert "| Country unknown | 5 | 2 |" in text
    assert text.index("| Topics unknown |") < text.index("| Country unknown |")


def test_few_examples_per_kind_new_first():
    entries = [entry("topics_unknown", f"t{i:02d}", new=(i == 9)) for i in range(40)]
    text = review.issue_markdown(entries, [metric()], "2026-12-17T00:00:00Z")
    examples = [line for line in text.splitlines() if line.startswith("- topics_unknown")]
    assert len(examples) == review.ISSUE_EXAMPLES_PER_KIND
    assert examples[0] == "- topics_unknown t09 (new)"
    assert "- …and 37 more" in text


def test_no_override_advice_or_yaml():
    entries = [entry(kind, f"k{i}") for i in range(30) for kind in review.KIND_INFO]
    text = review.issue_markdown(entries, [metric()], "2026-12-17T00:00:00Z")
    assert "```" not in text
    assert "add its YAML" not in text and "- edition:" not in text
    assert "in a pull request" not in text and "override_yaml" not in text


def test_text_stays_short_for_a_large_queue():
    entries = [entry(kind, f"k{i}") for i in range(2000) for kind in ("topics_unknown", "country_unknown")]
    text = review.issue_markdown(entries, [metric()], "2026-12-17T00:00:00Z")
    assert len(text) < 8000


def test_quality_warning_lists_each_crossed_limit():
    text = review.issue_markdown([entry("topics_unknown", "a")], [metric(ok=False)], "2026-12-17T00:00:00Z")
    assert "> [!WARNING]" in text
    assert "> - Editions joined to a ranking: 90.0% (warning when under 95%)" in text


def test_unknown_kind_still_listed():
    text = review.issue_markdown([entry("something_new", "a")], [metric()], "2026-12-17T00:00:00Z")
    assert "| Something new | 1 | 0 |  |  |" in text


def test_empty_queue():
    text = review.issue_markdown([], [metric()], "2026-12-17T00:00:00Z")
    assert "The review queue is empty." in text and "|" not in text
