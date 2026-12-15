Updated 2026-12-15T18:24:01Z.

**862** entries in the queue, **31** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (2 new)

- ecir-2025: country ambiguous for "Lucca, Tuscany" (the location names cities in more than one country)

  ```yaml
  - edition: ecir-2025
    country:   # CA, IT
    city: Lucca
  ```

- icvrv-2025: country ambiguous for "Bogota, Colombia and Tianjin, China (Hybrid)" (the location names more than one country)

  ```yaml
  - edition: icvrv-2025
    country:   # CN, CO
    city: Bogota
  ```

### Event dates dropped (6 new)

- aaai-8120-2027: no plausible event dates for 2027 (openreview:AAAI.org/2027/Bridge/StreamingCL 2026-11-06..2026-11-06 (wrong_year))

  ```yaml
  - edition: aaai-8120-2027
    start:   # YYYY-MM-DD
    end: 
  ```

- aics-2027: no plausible event dates for 2027 (openreview:AAAI.org/2027/Workshop/AICS 2026-10-12..2026-10-12 (wrong_year))

  ```yaml
  - edition: aics-2027
    start:   # YYYY-MM-DD
    end: 
  ```

- dai-708a-2027: no plausible event dates for 2027 (openreview:AAAI.org/2027/Workshop/DAI 2026-10-09..2026-10-09 (wrong_year))

  ```yaml
  - edition: dai-708a-2027
    start:   # YYYY-MM-DD
    end: 
  ```

- eacl-37e4-2027: no plausible event dates for 2027 (openreview:eacl.org/EACL/2027/INFW 2026-11-09..2026-11-09 (wrong_year))

  ```yaml
  - edition: eacl-37e4-2027
    start:   # YYYY-MM-DD
    end: 
  ```

- midl-2027-92ac: no plausible event dates for 2027 (openreview:MIDL.io/2027/Clinical_Translation_and_Validation 2026-09-14..2026-09-14 (wrong_year))

  ```yaml
  - edition: midl-2027-92ac
    start:   # YYYY-MM-DD
    end: 
  ```

- naacl-c4ea-2027: no plausible event dates for 2027 (openreview:aclweb.org/NAACL/2027/SRW 2026-09-13..2026-09-13 (wrong_year))

  ```yaml
  - edition: naacl-c4ea-2027
    start:   # YYYY-MM-DD
    end: 
  ```

### Publisher ambiguous (2 new)

- sec-1fbe-2025: several publishers named in "ACM/IEEE Symposium on Edge Computing"

  ```yaml
  - edition: sec-1fbe-2025
    publisher: IEEE
  ```

- sec-1fbe-2026: several publishers named in "ACM/IEEE Symposium on Edge Computing"

  ```yaml
  - edition: sec-1fbe-2026
    publisher: IEEE
  ```

### Rank ambiguous (16 new)

- AAAI (aaai-8120) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: aaai-8120
    ranking:
      ICORE2026: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2023: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2021: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2020: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2018: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2017: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2014: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2013: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      CORE2008: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
      ERA2010: {acronym: "AAAI", title: "National Conference of the American Association for Artificial Intelligence"}
      # or: none
  ```

- AITC (aitc-d90a) in CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: aitc-d90a
    ranking:
      CORE2018: {acronym: "AITC", title: "Advances in the Theory of Computing"}
      # or: none
      CORE2017: {acronym: "AITC", title: "Advances in the Theory of Computing"}
      # or: none
      CORE2014: {acronym: "AITC", title: "Advances in the Theory of Computing"}
      # or: none
      CORE2013: {acronym: "AITC", title: "Advances in the Theory of Computing"}
      # or: none
      ERA2010: {acronym: "AITC", title: "Advances in the Theory of Computing"}
      # or: none
  ```

- CCS (ccs-299e) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: ccs-299e
    ranking:
      ICORE2026: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2023: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2021: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2020: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2018: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2017: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2014: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2013: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      CORE2008: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
      ERA2010: {acronym: "CCS", title: "ACM Conference on Computer and Communications Security"}
      # or: none
  ```

- COLING (coling-49f5) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: coling-49f5
    ranking:
      ICORE2026: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2023: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2021: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2020: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2018: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2017: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2014: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2013: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      CORE2008: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
      ERA2010: {acronym: "COLING", title: "International Conference on Computational Linguistics"}
      # or: none
  ```

- EACL (eacl-37e4) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: eacl-37e4
    ranking:
      ICORE2026: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2023: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2021: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2020: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2018: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2017: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2014: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2013: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      CORE2008: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
      ERA2010: {acronym: "EACL", title: "European Association for Computational Linguistics"}
      # or: none
  ```

- FSE (fse-f39d) in CORE2008: the acronym matches but the titles are very different

  ```yaml
  - series: fse-f39d
    ranking:
      CORE2008: {acronym: "FSE", title: "ACM International Conference on the Foundations of Software Engineering (was ESEC/FSE, changed 2024; duplicate previously listed as ESEC, removed from DB)"}
      # or: none
  ```

- ICCCI (iccci-f0f6) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: iccci-f0f6
    ranking:
      ICORE2026: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2023: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2021: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2020: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2018: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2017: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2014: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      CORE2013: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
      ERA2010: {acronym: "ICCCI", title: "International Conference on Computational Collective Intelligence"}
      # or: none
  ```

- ICSE (icse-0c1f) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: icse-0c1f
    ranking:
      ICORE2026: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2023: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2021: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2020: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2018: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2017: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2014: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2013: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      CORE2008: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
      ERA2010: {acronym: "ICSE", title: "International Conference on Software Engineering"}
      # or: none
  ```

- ISPR (ispr-069f) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: ispr-069f
    ranking:
      ICORE2026: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2023: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2021: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2020: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2018: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2017: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2014: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      CORE2013: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
      ERA2010: {acronym: "ISPR", title: "Annual International Workshop on Presence"}
      # or: none
  ```

- MICCAI (miccai-1369) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-1369
    ranking:
      ICORE2026: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2023: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2021: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2020: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2018: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2017: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2014: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2013: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      ERA2010: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
  ```

- MICCAI (miccai-242a) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-242a
    ranking:
      ICORE2026: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2023: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2021: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2020: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2018: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2017: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2014: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2013: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      ERA2010: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
  ```

- MICCAI (miccai-4095) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-4095
    ranking:
      ICORE2026: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2023: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2021: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2020: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2018: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2017: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2014: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2013: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      ERA2010: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
  ```

- MICCAI (miccai-5ba7) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-5ba7
    ranking:
      ICORE2026: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2023: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2021: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2020: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2018: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2017: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2014: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      CORE2013: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
      ERA2010: {acronym: "MICCAI", title: "Medical Image Computing and Computer-Assisted Intervention"}
      # or: none
  ```

- NAACL (naacl-c4ea) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: naacl-c4ea
    ranking:
      ICORE2026: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2023: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2021: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2020: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2018: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2017: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2014: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2013: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      CORE2008: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
      ERA2010: {acronym: "NAACL", title: "North American Association for Computational Linguistics"}
      # or: none
  ```

- SAS (sas-ce8c) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: sas-ce8c
    ranking:
      ICORE2026: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2023: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2021: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2020: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2018: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2017: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2014: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2013: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      CORE2008: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
      ERA2010: {acronym: "SAS", title: "Static Analysis Symposium"}
      # or: none
  ```

- SEC (sec-1fbe) in CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: sec-1fbe
    ranking:
      CORE2020: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or: none
      CORE2018: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or: none
      CORE2017: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or: none
      CORE2014: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or: none
      CORE2013: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or: none
      ERA2010: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or: none
  ```

### Topics unknown (5 new)

- eacl-37e4-2027: no topic for "International FrameNet Workshop 2027"

  ```yaml
  - edition: eacl-37e4-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ehpwas-e63c-2026: no topic for "WiMob - eHPWAS'26 - last call - firm extended deadline July 31"

  ```yaml
  - edition: ehpwas-e63c-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- isse-f9a8-2021: no topic for "Special Session on Critical Systems and Infrastructure, IEEE International Symposium on Systems Engineering"

  ```yaml
  - edition: isse-f9a8-2021
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- miccai-1369-2026: no topic for "SynthOCT Challenge 2026"

  ```yaml
  - edition: miccai-1369-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- naacl-c4ea-2027: no topic for "NAACL Student Research Workshop"

  ```yaml
  - edition: naacl-c4ea-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

