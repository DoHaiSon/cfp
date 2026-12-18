Updated 2026-12-18T12:42:52Z.

**617** cases the pipeline could not decide on its own, **1** new since the last run.

They are not fixed one by one. Each kind below comes from one rule in the pipeline, and improving that rule clears every case it covers on the next weekly run. The full list is in `data/review/queue.json`.

| Kind | Cases | New | What it means | Rule in |
|---|---:|---:|---|---|
| Source topic unmapped | 484 | 0 | A topic label from a source matches no topic of ours | `data/taxonomy/source_topic_map.yaml`, `pipeline/normalize/topics.py` |
| Topics unknown | 104 | 0 | No topic could be read for the event | `pipeline/normalize/topics.py` |
| Unparsed record | 12 | 0 | A source record has no acronym or year | `pipeline/normalize/extract.py`, the source adapter |
| Possible duplicate | 8 | 0 | Two records may be the same event, but the signals are weak | `pipeline/normalize/dedupe.py` |
| Country unknown | 5 | 0 | No country could be read from the location | `pipeline/normalize/country.py` |
| Country ambiguous | 4 | 1 | The location fits more than one country | `pipeline/normalize/country.py` |

<details><summary>A few examples of each kind</summary>

**Source topic unmapped**

- Source topic "3d hydrological connectivity of wadis." has no mapping (1 editions)
- Source topic "accelerators" has no mapping (2 editions)
- Source topic "accountability" has no mapping (1 editions)
- …and 481 more

**Topics unknown**

- 26thasdc-2026: no topic for "The 26th international conference of the college of dentistry"
- 3congresomadrid-2027: no topic for "III Congreso en Innovación Docente de las Universidades Madrileñas"
- 46thistteannualconference-2027: no topic for "46th ISTTE Annual Conference"
- …and 101 more

**Unparsed record**

- easychair:2ndplw: no year in the record (2nd Philawson Workshop: Contemporary Views on Social Ontology and Philosophy of Law)
- easychair:AIMERS26_MAM: no year in the record (Make - A - Mark)
- easychair:ASNJ0: no year in the record (Aintelia Science Notes)
- …and 9 more

**Possible duplicate**

- AAME (conferencepartner:4385-2027) and AAME (official:aame-2027) share only the acronym_year signal
- AAME (conferencepartner:4385-2027) and AAME (wikicfp:201225) share only the acronym_year signal
- ACR (easychair:ACR27) and ACR (official:acr-1422-2027) share only the acronym_year signal
- …and 5 more

**Country unknown**

- afrilangai-2026: country unknown for "Makerere University" (no country or known city in the location (homepage domain suggests IO, not used alone))
- icact-2024: country unknown for "Phoenix PyeongChang" (no country or known city in the location)
- icicip-2027: country unknown for "Vientiane and Luang Prabang" (no country or known city in the location (homepage domain suggests HK, not used alone))
- …and 2 more

**Country ambiguous**

- seacah-2027: country ambiguous for "Japan & University College London, United Kingdom" (the location names more than one country) (new)
- aiih-2027: country ambiguous for "Oxford" (Oxford exists in several countries)
- oracle-2027: country ambiguous for "Athens" (Athens exists in several countries)
- …and 1 more

</details>

