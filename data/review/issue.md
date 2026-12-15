Updated 2026-12-15T19:54:11Z.

> [!WARNING]
> Quality limits crossed: New possible duplicates (331)

**1169** entries in the queue, **342** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country unknown (7 new)

- bpm-2027: country unknown for "" (no location given)

  ```yaml
  - edition: bpm-2027
    country:   # ?
    city: 
  ```

- cgo-2027: country unknown for "" (no location given)

  ```yaml
  - edition: cgo-2027
    country:   # ?
    city: 
  ```

- ec-2027: country unknown for "" (no location given)

  ```yaml
  - edition: ec-2027
    country:   # ?
    city: 
  ```

- ecc-2027: country unknown for "" (no location given)

  ```yaml
  - edition: ecc-2027
    country:   # ?
    city: 
  ```

- hri-2027: country unknown for "" (no location given)

  ```yaml
  - edition: hri-2027
    country:   # ?
    city: 
  ```

- seams-2027: country unknown for "" (no location given)

  ```yaml
  - edition: seams-2027
    country:   # ?
    city: 
  ```

- spawc-2027: country unknown for "" (no location given)

  ```yaml
  - edition: spawc-2027
    country:   # ?
    city: 
  ```

### Possible duplicate (331 new)

- AAAI (aideadlines:aaai26) and AI (official:ai-2026) share only the name signal

  ```yaml
  - same: [aideadlines:aaai26, official:ai-2026]
  # or, when they are different events:
  - different: [aideadlines:aaai26, official:ai-2026]
  ```

- AAAI (aideadlines:aaai27) and AAAI (official:aaai-8120-2027) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:aaai27, official:aaai-8120-2027]
  # or, when they are different events:
  - different: [aideadlines:aaai27, official:aaai-8120-2027]
  ```

- AAAI (ccfddl:aaai26) and AI (official:ai-2026) share only the name signal

  ```yaml
  - same: [ccfddl:aaai26, official:ai-2026]
  # or, when they are different events:
  - different: [ccfddl:aaai26, official:ai-2026]
  ```

- AAAI (ccfddl:aaai27) and AAAI (official:aaai-8120-2027) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:aaai27, official:aaai-8120-2027]
  # or, when they are different events:
  - different: [ccfddl:aaai27, official:aaai-8120-2027]
  ```

- AAAI (official:aaai-8120-2027) and AAAI (openreview:AAAI.org/2027/AI_Alignment_Track) share only the acronym_year signal

  ```yaml
  - same: [official:aaai-8120-2027, openreview:AAAI.org/2027/AI_Alignment_Track]
  # or, when they are different events:
  - different: [official:aaai-8120-2027, openreview:AAAI.org/2027/AI_Alignment_Track]
  ```

- AAAI (official:aaai-8120-2027) and AAAI (openreview:AAAI.org/2027/Bridge/ClimateSignal) share only the acronym_year signal

  ```yaml
  - same: [official:aaai-8120-2027, openreview:AAAI.org/2027/Bridge/ClimateSignal]
  # or, when they are different events:
  - different: [official:aaai-8120-2027, openreview:AAAI.org/2027/Bridge/ClimateSignal]
  ```

- AAAI (official:aaai-8120-2027) and AAAI (openreview:AAAI.org/2027/Innovative_Applications_of_AI) share only the acronym_year signal

  ```yaml
  - same: [official:aaai-8120-2027, openreview:AAAI.org/2027/Innovative_Applications_of_AI]
  # or, when they are different events:
  - different: [official:aaai-8120-2027, openreview:AAAI.org/2027/Innovative_Applications_of_AI]
  ```

- ACM MM (ccfddl:mm27) and MMM (official:mmm-2027) share only the name signal

  ```yaml
  - same: [ccfddl:mm27, official:mmm-2027]
  # or, when they are different events:
  - different: [ccfddl:mm27, official:mmm-2027]
  ```

- ACSIT (official:acsit-2027) and FCST (wikicfp:202738) share only the name signal

  ```yaml
  - same: [official:acsit-2027, wikicfp:202738]
  # or, when they are different events:
  - different: [official:acsit-2027, wikicfp:202738]
  ```

- ACVRA (official:acvra-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204872]
  ```

- ACVRA (official:acvra-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204805]
  ```

- ACVRA (official:acvra-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204817]
  ```

- ACVRA (official:acvra-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204816]
  ```

- ACVRA (official:acvra-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204795]
  ```

- ACVRA (official:acvra-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204853]
  ```

- ACVRA (official:acvra-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204487]
  ```

- ACVRA (official:acvra-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:195048]
  ```

- ACVRA (official:acvra-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204464]
  ```

- ACVRA (official:acvra-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204423]
  ```

- ACVRA (official:acvra-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:acvra-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:acvra-2027, wikicfp:204415]
  ```

- AI (official:ai-2026) and EDUAI (wikicfp:191434) share only the name signal

  ```yaml
  - same: [official:ai-2026, wikicfp:191434]
  # or, when they are different events:
  - different: [official:ai-2026, wikicfp:191434]
  ```

- AI (official:ai-2026) and IJSCAI (wikicfp:199700) share only the name signal

  ```yaml
  - same: [official:ai-2026, wikicfp:199700]
  # or, when they are different events:
  - different: [official:ai-2026, wikicfp:199700]
  ```

- AICS (official:aics-8a3f-2026) and CACC (wikicfp:190900) share only the host signal

  ```yaml
  - same: [official:aics-8a3f-2026, wikicfp:190900]
  # or, when they are different events:
  - different: [official:aics-8a3f-2026, wikicfp:190900]
  ```

- AICS (official:aics-8a3f-2026) and CIR (wikicfp:204170) share only the host signal

  ```yaml
  - same: [official:aics-8a3f-2026, wikicfp:204170]
  # or, when they are different events:
  - different: [official:aics-8a3f-2026, wikicfp:204170]
  ```

- AICS (official:aics-8a3f-2026) and ICAID (wikicfp:192334) share only the host signal

  ```yaml
  - same: [official:aics-8a3f-2026, wikicfp:192334]
  # or, when they are different events:
  - different: [official:aics-8a3f-2026, wikicfp:192334]
  ```

- AICS (official:aics-8a3f-2026) and ICCVDA (wikicfp:202910) share only the host signal

  ```yaml
  - same: [official:aics-8a3f-2026, wikicfp:202910]
  # or, when they are different events:
  - different: [official:aics-8a3f-2026, wikicfp:202910]
  ```

- AICS (official:aics-8a3f-2026) and IPOR (wikicfp:202870) share only the host signal

  ```yaml
  - same: [official:aics-8a3f-2026, wikicfp:202870]
  # or, when they are different events:
  - different: [official:aics-8a3f-2026, wikicfp:202870]
  ```

- AICS (official:aics-8a3f-2026) and MLCIPR (wikicfp:204234) share only the host signal

  ```yaml
  - same: [official:aics-8a3f-2026, wikicfp:204234]
  # or, when they are different events:
  - different: [official:aics-8a3f-2026, wikicfp:204234]
  ```

- AISIS (official:aisis-2027) and ACVRA (wikicfp:204751) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204751]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204751]
  ```

- AISIS (official:aisis-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204872]
  ```

- AISIS (official:aisis-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204817]
  ```

- AISIS (official:aisis-2027) and BDICN (wikicfp:204663) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204663]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204663]
  ```

- AISIS (official:aisis-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204816]
  ```

- AISIS (official:aisis-2027) and CAIC (wikicfp:204731) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204731]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204731]
  ```

- AISIS (official:aisis-2027) and CAICE (wikicfp:204641) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204641]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204641]
  ```

- AISIS (official:aisis-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204853]
  ```

- AISIS (official:aisis-2027) and EICE (wikicfp:204683) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204683]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204683]
  ```

- AISIS (official:aisis-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204487]
  ```

- AISIS (official:aisis-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:195048]
  ```

- AISIS (official:aisis-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204464]
  ```

- AISIS (official:aisis-2027) and ICCECE (wikicfp:204632) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204632]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204632]
  ```

- AISIS (official:aisis-2027) and ICEAAI (wikicfp:204631) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204631]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204631]
  ```

- AISIS (official:aisis-2027) and ICSCIS (wikicfp:204353) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204353]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204353]
  ```

- AISIS (official:aisis-2027) and ISCAIT (wikicfp:204547) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204547]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204547]
  ```

- AISIS (official:aisis-2027) and ISCD (wikicfp:204304) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204304]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204304]
  ```

- AISIS (official:aisis-2027) and ISIP (wikicfp:204546) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204546]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204546]
  ```

- AISIS (official:aisis-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204423]
  ```

- AISIS (official:aisis-2027) and RPIC (wikicfp:204351) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204351]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204351]
  ```

- AISIS (official:aisis-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:aisis-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:aisis-2027, wikicfp:204415]
  ```

- AISTATS (aideadlines:aistats26) and AI (official:ai-2026) share only the name signal

  ```yaml
  - same: [aideadlines:aistats26, official:ai-2026]
  # or, when they are different events:
  - different: [aideadlines:aistats26, official:ai-2026]
  ```

- AISTATS (ccfddl:aistats26) and AI (official:ai-2026) share only the name signal

  ```yaml
  - same: [ccfddl:aistats26, official:ai-2026]
  # or, when they are different events:
  - different: [ccfddl:aistats26, official:ai-2026]
  ```

- BDICN (official:bdicn-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204872]
  ```

- BDICN (official:bdicn-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204805]
  ```

- BDICN (official:bdicn-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204817]
  ```

- BDICN (official:bdicn-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204816]
  ```

- BDICN (official:bdicn-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204795]
  ```

- BDICN (official:bdicn-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204853]
  ```

- BDICN (official:bdicn-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204487]
  ```

- BDICN (official:bdicn-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:195048]
  ```

- BDICN (official:bdicn-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204464]
  ```

- BDICN (official:bdicn-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204423]
  ```

- BDICN (official:bdicn-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:bdicn-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:bdicn-2027, wikicfp:204415]
  ```

- CAIC (official:caic-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204872]
  ```

- CAIC (official:caic-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204805]
  ```

- CAIC (official:caic-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204817]
  ```

- CAIC (official:caic-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204816]
  ```

- CAIC (official:caic-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204795]
  ```

- CAIC (official:caic-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204853]
  ```

- CAIC (official:caic-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204487]
  ```

- CAIC (official:caic-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:195048]
  ```

- CAIC (official:caic-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204464]
  ```

- CAIC (official:caic-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204423]
  ```

- CAIC (official:caic-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:caic-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:caic-2027, wikicfp:204415]
  ```

### Publisher ambiguous (2 new)

### Rank ambiguous (1 new)

### Topics unknown (1 new)

…and 262 more new entries in `data/review/queue.json`.
