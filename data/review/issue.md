Updated 2026-12-17T09:25:55Z.

**292** cases the pipeline could not decide on its own, **0** new since the last run.

They are not fixed one by one. Each kind below comes from one rule in the pipeline, and improving that rule clears every case it covers on the next weekly run. The full list is in `data/review/queue.json`.

| Kind | Cases | New | What it means | Rule in |
|---|---:|---:|---|---|
| Country unknown | 216 | 0 | No country could be read from the location | `pipeline/normalize/country.py` |
| Topics unknown | 47 | 0 | No topic could be read for the event | `pipeline/normalize/topics.py` |
| Country ambiguous | 10 | 0 | The location fits more than one country | `pipeline/normalize/country.py` |
| Event dates dropped | 8 | 0 | The event dates read from the sources were not plausible | `pipeline/normalize/event_dates.py` |
| Source topic unmapped | 7 | 0 | A topic label from a source matches no topic of ours | `data/taxonomy/source_topic_map.yaml`, `pipeline/normalize/topics.py` |
| Possible duplicate | 3 | 0 | Two records may be the same event, but the signals are weak | `pipeline/normalize/dedupe.py` |
| Unparsed record | 1 | 0 | A source record has no acronym or year | `pipeline/normalize/extract.py`, the source adapter |

<details><summary>A few examples of each kind</summary>

**Country unknown**

- aaaaccounting-2027: country unknown for "" (no location given)
- aaaanthropology-2026: country unknown for "" (no location given)
- aaal-2027: country unknown for "" (no location given)
- …and 213 more

**Topics unknown**

- aial-2026: no topic for "Annual Scientific Symposium 2026"
- anela-2027: no topic for "Anéla conference 2027"
- arrsi-2026: no topic for "First Workshop on Autonomous Research and Recursive Self-Improvement (ARRSI 2026)"
- …and 44 more

**Country ambiguous**

- aiih-2027: country ambiguous for "Oxford" (Oxford exists in several countries)
- ecir-2025: country ambiguous for "Lucca, Tuscany" (the location names cities in more than one country)
- icdar-2027: country ambiguous for "Shivakumara Palaiahnakote, UK" (the location names more than one country)
- …and 7 more

**Event dates dropped**

- apexai-2027: no plausible event dates for 2027 (openreview:HiPEAC.net/2027/Workshop/APEX-AI 2026-12-19..2026-12-19 (wrong_year))
- calipose-2027: no plausible event dates for 2027 (openreview:thecvf.com/WACV/2027/Workshop/CALIPOSE 2026-12-04..2026-12-04 (wrong_year))
- depling-2023: no plausible event dates for 2023 (wikicfp:169901 2023-03-09..2023-09-12 (too_long))
- …and 5 more

**Source topic unmapped**

- Source topic "compter science" has no mapping (1 editions)
- Source topic "cuture studies" has no mapping (1 editions)
- Source topic "multi-scale artificial intelli" has no mapping (1 editions)
- …and 4 more

**Possible duplicate**

- AAME (conferencepartner:4385-2027) and AAME (official:aame-2027) share only the acronym_year signal
- AAME (conferencepartner:4385-2027) and AAME (wikicfp:201225) share only the acronym_year signal
- IEEE/ACM CGO (ccfddl:cgo2027) and CGO (official:cgo-2027) share only the name signal

**Unparsed record**

- openreview:SFU.ca/Spring_2027/CMPT105W: no acronym in the record (Social Issues and Communication Strategies in Computing Science: Course Project)

</details>

