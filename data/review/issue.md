Updated 2026-12-17T09:36:25Z.

**65** cases the pipeline could not decide on its own, **0** new since the last run.

They are not fixed one by one. Each kind below comes from one rule in the pipeline, and improving that rule clears every case it covers on the next weekly run. The full list is in `data/review/queue.json`.

| Kind | Cases | New | What it means | Rule in |
|---|---:|---:|---|---|
| Topics unknown | 47 | 0 | No topic could be read for the event | `pipeline/normalize/topics.py` |
| Source topic unmapped | 7 | 0 | A topic label from a source matches no topic of ours | `data/taxonomy/source_topic_map.yaml`, `pipeline/normalize/topics.py` |
| Country unknown | 5 | 0 | No country could be read from the location | `pipeline/normalize/country.py` |
| Country ambiguous | 3 | 0 | The location fits more than one country | `pipeline/normalize/country.py` |
| Possible duplicate | 3 | 0 | Two records may be the same event, but the signals are weak | `pipeline/normalize/dedupe.py` |

<details><summary>A few examples of each kind</summary>

**Topics unknown**

- aial-2026: no topic for "Annual Scientific Symposium 2026"
- anela-2027: no topic for "Anéla conference 2027"
- arrsi-2026: no topic for "First Workshop on Autonomous Research and Recursive Self-Improvement (ARRSI 2026)"
- …and 44 more

**Source topic unmapped**

- Source topic "compter science" has no mapping (1 editions)
- Source topic "cuture studies" has no mapping (1 editions)
- Source topic "multi-scale artificial intelli" has no mapping (1 editions)
- …and 4 more

**Country unknown**

- afrilangai-2026: country unknown for "Makerere University" (no country or known city in the location (homepage domain suggests IO, not used alone))
- icact-2024: country unknown for "Phoenix PyeongChang" (no country or known city in the location)
- icicip-2027: country unknown for "Vientiane and Luang Prabang" (no country or known city in the location (homepage domain suggests HK, not used alone))
- …and 2 more

**Country ambiguous**

- aiih-2027: country ambiguous for "Oxford" (Oxford exists in several countries)
- oracle-2027: country ambiguous for "Athens" (Athens exists in several countries)
- wcncai4securenets-2027: country ambiguous for "Panama City" (Panama City exists in several countries)

**Possible duplicate**

- AAME (conferencepartner:4385-2027) and AAME (official:aame-2027) share only the acronym_year signal
- AAME (conferencepartner:4385-2027) and AAME (wikicfp:201225) share only the acronym_year signal
- IEEE/ACM CGO (ccfddl:cgo2027) and CGO (official:cgo-2027) share only the name signal

</details>

