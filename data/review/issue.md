Updated 2026-12-17T09:09:50Z.

> [!WARNING]
> Quality limits crossed:
> - Editions joined to a ranking (series listed in ICORE only): 94.4% (warning when under 95%)

**1227** cases the pipeline could not decide on its own, **63** new since the last run.

They are not fixed one by one. Each kind below comes from one rule in the pipeline, and improving that rule clears every case it covers on the next weekly run. The full list is in `data/review/queue.json`.

| Kind | Cases | New | What it means | Rule in |
|---|---:|---:|---|---|
| Source topic unmapped | 590 | 0 | A topic label from a source matches no topic of ours | `data/taxonomy/source_topic_map.yaml`, `pipeline/normalize/topics.py` |
| Topics unknown | 224 | 15 | No topic could be read for the event | `pipeline/normalize/topics.py` |
| Country unknown | 216 | 46 | No country could be read from the location | `pipeline/normalize/country.py` |
| Possible duplicate | 108 | 1 | Two records may be the same event, but the signals are weak | `pipeline/normalize/dedupe.py` |
| Rank ambiguous | 42 | 0 | A series matches more than one row of a ranking table | `pipeline/normalize/ranking.py` |
| Publisher ambiguous | 28 | 0 | The event names more than one publisher | `pipeline/normalize/build.py` |
| Country ambiguous | 10 | 1 | The location fits more than one country | `pipeline/normalize/country.py` |
| Event dates dropped | 8 | 0 | The event dates read from the sources were not plausible | `pipeline/normalize/event_dates.py` |
| Unparsed record | 1 | 0 | A source record has no acronym or year | `pipeline/normalize/extract.py`, the source adapter |

<details><summary>A few examples of each kind</summary>

**Source topic unmapped**

- Source topic "1. multi-agent systems" has no mapping (1 editions)
- Source topic "3d interaction" has no mapping (1 editions)
- Source topic "5GA" has no mapping (1 editions)
- …and 587 more

**Topics unknown**

- aial-2026: no topic for "Annual Scientific Symposium 2026" (new)
- animex-2026: no topic for "Animex Research and Innovation Conference" (new)
- bcgl-2026: no topic for "BCGL 18: Morphosyntactic Variation and Expressivity" (new)
- …and 221 more

**Country unknown**

- afrilangai-2026: country unknown for "Makerere University" (no country or known city in the location (homepage domain suggests IO, not used alone)) (new)
- ajcai-2026: country unknown for "" (no location given) (new)
- allerton-2025: country unknown for "" (no location given) (new)
- …and 213 more

**Possible duplicate**

- IEEE Humanoids (official:humanoids-2026) and Humanoids (openreview:IEEE.org/Humanoids/2026/HSR) share only the acronym_year signal (new)
- 25th ICBM (official:25thicbm-2027) and 25th IGAED (wikicfp:204670) share only the host signal
- 25th ICBM (official:25thicbm-2027) and ICABT (wikicfp:204520) share only the host signal
- …and 105 more

**Rank ambiguous**

- AIED (aied) in MSAR2014: two rows are almost equally close
- AJCAI (ajcai) in CORE2018, CORE2017, CORE2014, CORE2013: two rows are almost equally close
- ASE (ase) in MSAR2014: two rows are almost equally close
- …and 39 more

**Publisher ambiguous**

- acmcgo-2025: several publishers named in "The International Symposium on Code Generation and Optimization"
- acmcgo-2026: several publishers named in "The International Symposium on Code Generation and Optimization"
- acmcgo-2027: several publishers named in "The International Symposium on Code Generation and Optimization"
- …and 25 more

**Country ambiguous**

- icomp-2026: country ambiguous for "Casablanca, Morocco" (the location names more than one country) (new)
- aiih-2027: country ambiguous for "Oxford" (Oxford exists in several countries)
- ecir-2025: country ambiguous for "Lucca, Tuscany" (the location names cities in more than one country)
- …and 7 more

**Event dates dropped**

- apexai-2027: no plausible event dates for 2027 (openreview:HiPEAC.net/2027/Workshop/APEX-AI 2026-12-19..2026-12-19 (wrong_year))
- calipose-2027: no plausible event dates for 2027 (openreview:thecvf.com/WACV/2027/Workshop/CALIPOSE 2026-12-04..2026-12-04 (wrong_year))
- depling-2023: no plausible event dates for 2023 (wikicfp:169901 2023-03-09..2023-09-12 (too_long))
- …and 5 more

**Unparsed record**

- openreview:SFU.ca/Spring_2027/CMPT105W: no acronym in the record (Social Issues and Communication Strategies in Computing Science: Course Project)

</details>

