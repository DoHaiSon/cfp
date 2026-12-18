Updated 2026-12-18T02:31:59Z.

**615** cases the pipeline could not decide on its own, **550** new since the last run.

They are not fixed one by one. Each kind below comes from one rule in the pipeline, and improving that rule clears every case it covers on the next weekly run. The full list is in `data/review/queue.json`.

| Kind | Cases | New | What it means | Rule in |
|---|---:|---:|---|---|
| Source topic unmapped | 484 | 477 | A topic label from a source matches no topic of ours | `data/taxonomy/source_topic_map.yaml`, `pipeline/normalize/topics.py` |
| Topics unknown | 104 | 57 | No topic could be read for the event | `pipeline/normalize/topics.py` |
| Unparsed record | 12 | 12 | A source record has no acronym or year | `pipeline/normalize/extract.py`, the source adapter |
| Possible duplicate | 7 | 4 | Two records may be the same event, but the signals are weak | `pipeline/normalize/dedupe.py` |
| Country unknown | 5 | 0 | No country could be read from the location | `pipeline/normalize/country.py` |
| Country ambiguous | 3 | 0 | The location fits more than one country | `pipeline/normalize/country.py` |

<details><summary>A few examples of each kind</summary>

**Source topic unmapped**

- Source topic "3d hydrological connectivity of wadis." has no mapping (1 editions) (new)
- Source topic "accelerators" has no mapping (2 editions) (new)
- Source topic "accountability" has no mapping (1 editions) (new)
- …and 481 more

**Topics unknown**

- 26thasdc-2026: no topic for "The 26th international conference of the college of dentistry" (new)
- 3congresomadrid-2027: no topic for "III Congreso en Innovación Docente de las Universidades Madrileñas" (new)
- 46thistteannualconference-2027: no topic for "46th ISTTE Annual Conference" (new)
- …and 101 more

**Unparsed record**

- easychair:2ndplw: no year in the record (2nd Philawson Workshop: Contemporary Views on Social Ontology and Philosophy of Law) (new)
- easychair:AIMERS26_MAM: no year in the record (Make - A - Mark) (new)
- easychair:ASNJ0: no year in the record (Aintelia Science Notes) (new)
- …and 9 more

**Possible duplicate**

- ACR (easychair:ACR27) and ACR (official:acr-2027) share only the acronym_year signal (new)
- ICCE (easychair:ICCE2026) and ICCE (official:icce-vietnam-2026) share only the acronym_year signal (new)
- SAS (easychair:SAS2027) and SAS (edas:35706) share only the acronym_year signal (new)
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

</details>

