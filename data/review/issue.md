Updated 2026-12-15T21:54:44Z.

> [!WARNING]
> Quality limits crossed: New possible duplicates (217)

**1372** entries in the queue, **227** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country unknown (7 new)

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

- fasal-2027: country unknown for "UMass Amherst" (no country or known city in the location)

  ```yaml
  - edition: fasal-2027
    country:   # ?
    city: UMass Amherst
  ```

- fods-2027: country unknown for "University of Konstanz" (no country or known city in the location (homepage domain suggests IO, not used alone))

  ```yaml
  - edition: fods-2027
    country:   # IO
    city: University of Konstanz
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

### Possible duplicate (217 new)

- AAAI (aideadlines:aaai27) and AAAI (official:aaai-8120-2027) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:aaai27, official:aaai-8120-2027]
  # or, when they are different events:
  - different: [aideadlines:aaai27, official:aaai-8120-2027]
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

- CAICE (official:caice-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204872]
  ```

- CAICE (official:caice-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204805]
  ```

- CAICE (official:caice-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204817]
  ```

- CAICE (official:caice-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204816]
  ```

- CAICE (official:caice-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204795]
  ```

- CAICE (official:caice-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204853]
  ```

- CAICE (official:caice-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204487]
  ```

- CAICE (official:caice-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:195048]
  ```

- CAICE (official:caice-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204464]
  ```

- CAICE (official:caice-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204423]
  ```

- CAICE (official:caice-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:caice-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:caice-2027, wikicfp:204415]
  ```

- CC (ccfddl:cc27) and ICPC (official:icpc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:icpc-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:icpc-2027]
  ```

- CC (ccfddl:cc27) and ICSE (official:icse-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:icse-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:icse-2027]
  ```

- CC (ccfddl:cc27) and ICSE-CHASE (official:icsechase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:icsechase-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:icsechase-2027]
  ```

- CC (ccfddl:cc27) and SAFE-ML (official:safeml-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:safeml-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:safeml-2027]
  ```

- CC (ccfddl:cc27) and SEAMS (official:seams-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:seams-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:seams-2027]
  ```

- EACL (ccfddl:eacl27) and EACL (official:eacl-37e4-2027) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:eacl27, official:eacl-37e4-2027]
  # or, when they are different events:
  - different: [ccfddl:eacl27, official:eacl-37e4-2027]
  ```

- EACL (official:eacl-37e4-2027) and EACL (openreview:eacl.org/EACL/2027/Demo) share only the acronym_year signal

  ```yaml
  - same: [official:eacl-37e4-2027, openreview:eacl.org/EACL/2027/Demo]
  # or, when they are different events:
  - different: [official:eacl-37e4-2027, openreview:eacl.org/EACL/2027/Demo]
  ```

- EACL (official:eacl-37e4-2027) and EACL (openreview:eacl.org/EACL/2027/SRW) share only the acronym_year signal

  ```yaml
  - same: [official:eacl-37e4-2027, openreview:eacl.org/EACL/2027/SRW]
  # or, when they are different events:
  - different: [official:eacl-37e4-2027, openreview:eacl.org/EACL/2027/SRW]
  ```

- EASE (ccfddl:ease27) and ICPC (official:icpc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:icpc-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:icpc-2027]
  ```

- EASE (ccfddl:ease27) and ICSE (official:icse-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:icse-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:icse-2027]
  ```

- EASE (ccfddl:ease27) and ICSE-CHASE (official:icsechase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:icsechase-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:icsechase-2027]
  ```

- EASE (ccfddl:ease27) and SAFE-ML (official:safeml-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:safeml-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:safeml-2027]
  ```

- EASE (ccfddl:ease27) and SEAMS (official:seams-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:seams-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:seams-2027]
  ```

- FSE (ccfddl:fse27) and ICPC (official:icpc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:icpc-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:icpc-2027]
  ```

- FSE (ccfddl:fse27) and ICSE (official:icse-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:icse-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:icse-2027]
  ```

- FSE (ccfddl:fse27) and ICSE-CHASE (official:icsechase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:icsechase-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:icsechase-2027]
  ```

- FSE (ccfddl:fse27) and SAFE-ML (official:safeml-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:safeml-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:safeml-2027]
  ```

- FSE (ccfddl:fse27) and SEAMS (official:seams-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:seams-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:seams-2027]
  ```

- HPCA (ccfddl:hpca27) and ICPC (official:icpc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:icpc-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:icpc-2027]
  ```

- HPCA (ccfddl:hpca27) and ICSE (official:icse-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:icse-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:icse-2027]
  ```

- HPCA (ccfddl:hpca27) and ICSE-CHASE (official:icsechase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:icsechase-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:icsechase-2027]
  ```

- HPCA (ccfddl:hpca27) and SAFE-ML (official:safeml-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:safeml-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:safeml-2027]
  ```

- HPCA (ccfddl:hpca27) and SEAMS (official:seams-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:seams-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:seams-2027]
  ```

- ICCECE (official:iccece-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204872]
  ```

- ICCECE (official:iccece-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204805]
  ```

- ICCECE (official:iccece-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204817]
  ```

- ICCECE (official:iccece-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204816]
  ```

- ICCECE (official:iccece-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204795]
  ```

- ICCECE (official:iccece-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204853]
  ```

- ICCECE (official:iccece-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204487]
  ```

- ICCECE (official:iccece-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:195048]
  ```

- ICCECE (official:iccece-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204464]
  ```

- ICCECE (official:iccece-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204423]
  ```

- ICCECE (official:iccece-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:iccece-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:iccece-2027, wikicfp:204415]
  ```

- ICEAAI (official:iceaai-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204872]
  ```

- ICEAAI (official:iceaai-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204805]
  ```

- ICEAAI (official:iceaai-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204817]
  ```

- ICEAAI (official:iceaai-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204816]
  ```

- ICEAAI (official:iceaai-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204795]
  ```

- ICEAAI (official:iceaai-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204853]
  ```

- ICEAAI (official:iceaai-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204487]
  ```

- ICEAAI (official:iceaai-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:195048]
  ```

- ICEAAI (official:iceaai-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204464]
  ```

- ICEAAI (official:iceaai-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204423]
  ```

- ICEAAI (official:iceaai-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:iceaai-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:iceaai-2027, wikicfp:204415]
  ```

- ICML (ccfddl:icml27) and ICMLT--EI (official:icmltei-2027) share only the name signal

  ```yaml
  - same: [ccfddl:icml27, official:icmltei-2027]
  # or, when they are different events:
  - different: [ccfddl:icml27, official:icmltei-2027]
  ```

- ICNS (official:icns-2027) and AICT (wikicfp:204117) share only the host signal

  ```yaml
  - same: [official:icns-2027, wikicfp:204117]
  # or, when they are different events:
  - different: [official:icns-2027, wikicfp:204117]
  ```

### Publisher ambiguous (1 new)

### Rank ambiguous (1 new)

### Topics unknown (1 new)

…and 147 more new entries in `data/review/queue.json`.
