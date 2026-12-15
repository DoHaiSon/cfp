"""Normalize raw CFP records into the public JSON files the website reads.

The steps follow section 4 of the project plan: merge and deduplicate records,
resolve countries, assign topics, join rankings, set flags, then write the
review queue and the quality report. Nothing is guessed: a value that cannot be
resolved with enough confidence is marked ``unknown`` or ``ambiguous`` and is
sent to the review queue.
"""
