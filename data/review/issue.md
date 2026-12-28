Updated 2026-12-28T06:37:28Z.

**629** cases the pipeline could not decide on its own, **9** new since the last run.

They are not fixed one by one. Each kind below comes from one rule in the pipeline, and improving that rule clears every case it covers on the next weekly run. The full list is in `data/review/queue.json`.

| Kind | Cases | New | What it means | Rule in |
|---|---:|---:|---|---|
| Source topic unmapped | 493 | 5 | A topic label from a source matches no topic of ours | `data/taxonomy/source_topic_map.yaml`, `pipeline/normalize/topics.py` |
| Topics unknown | 106 | 1 | No topic could be read for the event | `pipeline/normalize/topics.py` |
| Unparsed record | 12 | 0 | A source record has no acronym or year | `pipeline/normalize/extract.py`, the source adapter |
| Possible duplicate | 7 | 1 | Two records may be the same event, but the signals are weak | `pipeline/normalize/dedupe.py` |
| Country unknown | 5 | 0 | No country could be read from the location | `pipeline/normalize/country.py` |
| Country ambiguous | 4 | 0 | The location fits more than one country | `pipeline/normalize/country.py` |
| Milestone dropped | 2 | 2 | A deadline was a far-future placeholder and was left out | `pipeline/normalize/flags.py` |

<details><summary>A few examples of each kind</summary>

**Source topic unmapped**

- Source topic "chip design" has no mapping (1 editions) (new)
- Source topic "drafts" has no mapping (1 editions) (new)
- Source topic "learning theory" has no mapping (1 editions) (new)
- …and 490 more

**Topics unknown**

- vlsisoc-2027: no topic for "IFIP/IEEE International Conference on Very Large Scale Integration SoC" (new)
- 26thasdc-2026: no topic for "The 26th international conference of the college of dentistry"
- 3congresomadrid-2027: no topic for "III Congreso en Innovación Docente de las Universidades Madrileñas"
- …and 103 more

**Unparsed record**

- easychair:2ndplw: no year in the record (2nd Philawson Workshop: Contemporary Views on Social Ontology and Philosophy of Law)
- easychair:AIMERS26_MAM: no year in the record (Make - A - Mark)
- easychair:ASNJ0: no year in the record (Aintelia Science Notes)
- …and 9 more

**Possible duplicate**

- EDULEARN (official:edulearn-2027) and EDULEARN (wikicfp:204524) share only the acronym_year signal (new)
- ACR (easychair:ACR27) and ACR (official:acr-1422-2027) share only the acronym_year signal
- CLOUD (conferencepartner:234-2027) and CLUSTER (official:cluster-2027) share only the name signal
- …and 4 more

**Country unknown**

- afrilangai-2026: country unknown for "Makerere University" (no country or known city in the location (homepage domain suggests IO, not used alone))
- icact-2024: country unknown for "Phoenix PyeongChang" (no country or known city in the location)
- icicip-2027: country unknown for "Vientiane and Luang Prabang" (no country or known city in the location (homepage domain suggests HK, not used alone))
- …and 2 more

**Country ambiguous**

- aiih-2027: country ambiguous for "Oxford" (Oxford exists in several countries)
- oracle-2027: country ambiguous for "Athens" (Athens exists in several countries)
- seacah-2027: country ambiguous for "Japan & University College London, United Kingdom" (the location names more than one country)
- …and 1 more

**Milestone dropped**

- depling-2023: placeholder milestone dates dropped (main submission 2922-11-15T23:59:00-12:00 (wikicfp:169901)) (new)
- dsa-2025: placeholder milestone dates dropped (main submission 2033-02-15T23:59:00-12:00 (wikicfp:185139)) (new)

</details>

