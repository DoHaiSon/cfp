Updated 2026-12-15T17:28:48Z.

> [!WARNING]
> Quality limits crossed: Editions joined to a ranking (series listed in ICORE only) (94.5%)

**801** entries in the queue, **76** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (8 new)

- medreasoner-2026: country ambiguous for "Atlanta, Georgia, USA" (the location names more than one country)

  ```yaml
  - edition: medreasoner-2026
    country:   # GE, US
    city: Atlanta
  ```

- nemo-fffd-2026: country ambiguous for "Sydney" (Sydney exists in several countries)

  ```yaml
  - edition: nemo-fffd-2026
    country:   # AU, CA, US
    city: Sydney
  ```

- neurrepsextendedabstracts-2026: country ambiguous for "Sydney, New South Wales, Australia" (the location names more than one country)

  ```yaml
  - edition: neurrepsextendedabstracts-2026
    country:   # AU, GB
    city: Sydney
  ```

- neurrepsproceedings-2026: country ambiguous for "Sydney, New South Wales, Australia" (the location names more than one country)

  ```yaml
  - edition: neurrepsproceedings-2026
    country:   # AU, GB
    city: Sydney
  ```

- physunderstand-2026: country ambiguous for "Sydney" (Sydney exists in several countries)

  ```yaml
  - edition: physunderstand-2026
    country:   # AU, CA, US
    city: Sydney
  ```

- physworldai-2026: country ambiguous for "Atlanta, Georgia, United States" (the location names more than one country)

  ```yaml
  - edition: physworldai-2026
    country:   # GE, US
    city: Atlanta
  ```

- physworldaiposter-2026: country ambiguous for "Atlanta, Georgia, United States" (the location names more than one country)

  ```yaml
  - edition: physworldaiposter-2026
    country:   # GE, US
    city: Atlanta
  ```

- queerinaiabilityinai-2026: country ambiguous for "Sydney, Paris, Atlanta" (Sydney exists in several countries)

  ```yaml
  - edition: queerinaiabilityinai-2026
    country:   # AU, CA, US
    city: Sydney
  ```

### Country unknown (2 new)

- fods-2027: country unknown for "University of Konstanz" (no country or known city in the location (homepage domain suggests IO, not used alone))

  ```yaml
  - edition: fods-2027
    country:   # IO
    city: University of Konstanz
  ```

- iicair-2027: country unknown for "Guru Gobind Singh Indraprastha University, East Delhi Campus, Surajmal Vihar, Delhi-110032" (no country or known city in the location)

  ```yaml
  - edition: iicair-2027
    country:   # ?
    city: Guru Gobind Singh Indraprastha University
  ```

### Possible duplicate (11 new)

- AAAI (aideadlines:aaai27) and AAAI (openreview:AAAI.org/2027/Bridge/StreamingCL) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:aaai27, openreview:AAAI.org/2027/Bridge/StreamingCL]
  # or, when they are different events:
  - different: [aideadlines:aaai27, openreview:AAAI.org/2027/Bridge/StreamingCL]
  ```

- AAAI (ccfddl:aaai27) and AAAI (openreview:AAAI.org/2027/Bridge/StreamingCL) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:aaai27, openreview:AAAI.org/2027/Bridge/StreamingCL]
  # or, when they are different events:
  - different: [ccfddl:aaai27, openreview:AAAI.org/2027/Bridge/StreamingCL]
  ```

- CCS (ccfddl:ccs26) and CCS (openreview:cssociety.org/CCS/2026/CSS) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:ccs26, openreview:cssociety.org/CCS/2026/CSS]
  # or, when they are different events:
  - different: [ccfddl:ccs26, openreview:cssociety.org/CCS/2026/CSS]
  ```

- MICCAI (aideadlines:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/BraTS-GoAT) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-GoAT]
  # or, when they are different events:
  - different: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-GoAT]
  ```

- MICCAI (aideadlines:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/BraTS-Inpainting) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Inpainting]
  # or, when they are different events:
  - different: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Inpainting]
  ```

- MICCAI (aideadlines:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/BraTS-Path) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Path]
  # or, when they are different events:
  - different: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Path]
  ```

- MICCAI (aideadlines:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/SynthOCT) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/SynthOCT]
  # or, when they are different events:
  - different: [aideadlines:miccai26, openreview:MICCAI.org/2026/Challenge/SynthOCT]
  ```

- MICCAI (ccfddl:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/BraTS-GoAT) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-GoAT]
  # or, when they are different events:
  - different: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-GoAT]
  ```

- MICCAI (ccfddl:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/BraTS-Inpainting) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Inpainting]
  # or, when they are different events:
  - different: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Inpainting]
  ```

- MICCAI (ccfddl:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/BraTS-Path) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Path]
  # or, when they are different events:
  - different: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/BraTS-Path]
  ```

- MICCAI (ccfddl:miccai26) and MICCAI (openreview:MICCAI.org/2026/Challenge/SynthOCT) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/SynthOCT]
  # or, when they are different events:
  - different: [ccfddl:miccai26, openreview:MICCAI.org/2026/Challenge/SynthOCT]
  ```

### Rank ambiguous (14 new)

- AAAI (aaai) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: aaai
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

- AAAI (aaai-d10f) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: aaai-d10f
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

- AJCAI (ajcai) in CORE2018, CORE2017, CORE2014, CORE2013: two rows are almost equally close

  ```yaml
  - series: ajcai
    ranking:
      CORE2018: {acronym: "AI", title: "Australasian Joint Conference on Artificial Intelligence"}
      # or {acronym: "AusAI", title: "Australian Joint Conference on Artificial Intelligence"}
      # or: none
      CORE2017: {acronym: "AI", title: "Australasian Joint Conference on Artificial Intelligence"}
      # or {acronym: "AusAI", title: "Australian Joint Conference on Artificial Intelligence"}
      # or: none
      CORE2014: {acronym: "AI", title: "Australasian Joint Conference on Artificial Intelligence"}
      # or {acronym: "AusAI", title: "Australian Joint Conference on Artificial Intelligence"}
      # or: none
      CORE2013: {acronym: "AI", title: "Australasian Joint Conference on Artificial Intelligence"}
      # or {acronym: "AusAI", title: "Australian Joint Conference on Artificial Intelligence"}
      # or: none
  ```

- CCS (ccs-67a4) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: ccs-67a4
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

- CoData (codata) in CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: codata
    ranking:
      CORE2018: {acronym: "CODATA", title: "Committee on Data for Science and Technology"}
      # or: none
      CORE2017: {acronym: "CODATA", title: "Committee on Data for Science and Technology"}
      # or: none
      CORE2014: {acronym: "CODATA", title: "Committee on Data for Science and Technology"}
      # or: none
      CORE2013: {acronym: "CODATA", title: "Committee on Data for Science and Technology"}
      # or: none
      ERA2010: {acronym: "CODATA", title: "Committee on Data for Science and Technology"}
      # or: none
  ```

- ECCV (eccv) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: eccv
    ranking:
      ICORE2026: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2023: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2021: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2020: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2018: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2017: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2014: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2013: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2008: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      ERA2010: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
  ```

- ICIS (icis) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: icis
    ranking:
      ICORE2026: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or: none
      CORE2023: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or: none
      CORE2021: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or: none
      CORE2020: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or: none
      CORE2018: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or {acronym: "ICIS", title: "International Conference on Interaction Sciences: Information Technology, Culture and Human"}
      # or {acronym: "ICIS", title: "International Conference on Information Systems"}
      # or: none
      CORE2017: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or {acronym: "ICIS", title: "International Conference on Interaction Sciences: Information Technology, Culture and Human"}
      # or {acronym: "ICIS", title: "International Conference on Information Systems"}
      # or: none
      CORE2014: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or {acronym: "ICIS", title: "International Conference on Interaction Sciences: Information Technology, Culture and Human"}
      # or {acronym: "ICIS", title: "International Conference on Information Systems"}
      # or: none
      CORE2013: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or {acronym: "ICIS", title: "International Conference on Interaction Sciences: Information Technology, Culture and Human"}
      # or {acronym: "ICIS", title: "International Conference on Information Systems"}
      # or: none
      CORE2008: {acronym: "ICIS", title: "International Conference on Information Systems"}
      # or: none
      ERA2010: {acronym: "ICIS", title: "IEEE/ACIS International Conference on Computer and Information Science"}
      # or {acronym: "ICIS", title: "International Conference on Interaction Sciences: Information Technology, Culture and Human"}
      # or {acronym: "ICIS", title: "International Conference on Information Systems"}
      # or: none
  ```

- ICLR (iclr) in ICORE2026, CORE2023, CORE2021: the acronym matches but the titles are very different

  ```yaml
  - series: iclr
    ranking:
      ICORE2026: {acronym: "ICLR", title: "International Conference on Learning Representations"}
      # or: none
      CORE2023: {acronym: "ICLR", title: "International Conference on Learning Representations"}
      # or: none
      CORE2021: {acronym: "ICLR", title: "International Conference on Learning Representations"}
      # or: none
  ```

- MICCAI (miccai-3497) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-3497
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

- MICCAI (miccai-51c3) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-51c3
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

- MICCAI (miccai-5aaf) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-5aaf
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

- MICCAI (miccai-a24e) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-a24e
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

- MICCAI (miccai-d9fc) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: miccai-d9fc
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

- NeurIPS (neurips) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: neurips
    ranking:
      ICORE2026: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2023: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2021: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2020: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2018: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2017: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2014: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2013: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      CORE2008: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
      ERA2010: {acronym: "NeurIPS", title: "Advances in Neural Information Processing Systems (was NIPS)"}
      # or: none
  ```

### Topics unknown (41 new)

- aaai-d10f-2027: no topic for "2nd Streaming Continual Learning AAAI Bridge 2027"

  ```yaml
  - edition: aaai-d10f-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- act-2027: no topic for "Tenth International Conference on Applied Category Theory"

  ```yaml
  - edition: act-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- astad-2027: no topic for "The 4th Workshop on Automated Spatial and Temporal Anomaly Detection (ASTAD)"

  ```yaml
  - edition: astad-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- calipose-2027: no topic for "2nd Camera Calibration and Pose Estimation Workshop"

  ```yaml
  - edition: calipose-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- citi-2027: no topic for "12th International Conference on Technologies and Innovation"

  ```yaml
  - edition: citi-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- codata-2027: no topic for "Workshop on Tacit Data Work: Eliciting Expertise in Human-Agent Collaborative Data Work"

  ```yaml
  - edition: codata-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- coriataln-2027: no topic for "22e Conférence en Recherche d’Information et Applications"

  ```yaml
  - edition: coriataln-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- dasip-2027: no topic for "DASIP 2027 Workshop"

  ```yaml
  - edition: dasip-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- data4vfm-2027: no topic for "Workshop on Data-Centric Learning for Visual and Multimodal Foundation Models"

  ```yaml
  - edition: data4vfm-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- dgfs-2027: no topic for "CL 2027 Poster Session"

  ```yaml
  - edition: dgfs-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eca-2027: no topic for "European Conference on Argumentation 2027"

  ```yaml
  - edition: eca-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- fods-2027: no topic for "Formal Diachronic Semantics 10"

  ```yaml
  - edition: fods-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- forc-2027: no topic for "8th Annual Symposium on the Foundations of Responsible Computing"

  ```yaml
  - edition: forc-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- gapbio-2027: no topic for "WACV2027 Workshop on Generative, Adversarial and Presentation Attacks in Biometrics"

  ```yaml
  - edition: gapbio-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- humanspatialexperience-2027: no topic for "CHI 2027 Workshop on Embedding Human Spatial Experience in Architectural Design Tools"

  ```yaml
  - edition: humanspatialexperience-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icis-2026: no topic for "ICIS 2026 Professional Development Workshop (PDW) on Autonomous Scholarship"

  ```yaml
  - edition: icis-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- laut-2027: no topic for "AAAI-27 Workshop on LLM Agents Under Threat in Cyberspace"

  ```yaml
  - edition: laut-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- lvr-2027: no topic for "WACV 2027 Workshop LVR"

  ```yaml
  - edition: lvr-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- makingsense-2027: no topic for "AAAI-27 Workshop on Making Sense: Foundation Models for Multisensory Intelligence"

  ```yaml
  - edition: makingsense-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- metaagents-2026: no topic for "First Workshop on Meta Agents: Managing Agents that Manage Agents"

  ```yaml
  - edition: metaagents-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- miccai-3497-2026: no topic for "SynthOCT Challenge 2026"

  ```yaml
  - edition: miccai-3497-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- miccai-5aaf-2026: no topic for "BraTS-GoAT: Segmentation Generalizability of Brain Tumor Sub-regions Across Tumors in Pre-operative MRI 2026"

  ```yaml
  - edition: miccai-5aaf-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- miccai-a24e-2026: no topic for "BraTS-Inpainting: Image synthesis (Inpainting) of brain tumor MRI"

  ```yaml
  - edition: miccai-a24e-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- miccai-d9fc-2026: no topic for "BraTS 2026 Challenge: Assessing the Heterogeneous Histologic Landscape of Glioma"

  ```yaml
  - edition: miccai-d9fc-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- musiml-1856-2026: no topic for "The 7th Muslims in ML (MusIML) Workshop at NeurIPS 2026"

  ```yaml
  - edition: musiml-1856-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- nemo-fffd-2026: no topic for "Neuro-Symbolic Embodied Intelligence"

  ```yaml
  - edition: nemo-fffd-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- neuralartifacts-2026: no topic for "Neural Network Artifacts as a New Data Modality"

  ```yaml
  - edition: neuralartifacts-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- neurrepsextendedabstracts-2026: no topic for "NeurIPS 2026 Workshop on Symmetry and Geometry in Neural Representations (Extended Abstract Track)"

  ```yaml
  - edition: neurrepsextendedabstracts-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- neurrepsproceedings-2026: no topic for "NeurIPS 2026 Workshop on Symmetry and Geometry in Neural Representations (Proceedings Track)"

  ```yaml
  - edition: neurrepsproceedings-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- odi-2026: no topic for "On-Device Intelligence: Foundation Models under Real-World Constraints"

  ```yaml
  - edition: odi-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- physunderstand-2026: no topic for "NeurIPS 2026 Workshop on Physical Understanding for Decision-Making: Bridging Foundation Models and Reliable Agents"

  ```yaml
  - edition: physunderstand-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- pretopostneurips-2026: no topic for "NeurIPS 2026 Workshop: Transitioning from Pre-Training to Post-Training"

  ```yaml
  - edition: pretopostneurips-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- prigmneurips-2026: no topic for "NeurIPS 2026 Workshop on Principles of Generative Modeling (PriGM)"

  ```yaml
  - edition: prigmneurips-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- pta-2026: no topic for "From Pretrained Representations to Acting Agents"

  ```yaml
  - edition: pta-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- rpsworkshop-2026: no topic for "Representations for the Physical Sciences Workshop @ NeurIPS 2026"

  ```yaml
  - edition: rpsworkshop-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- rws-2027: no topic for "Real World Surveillance: Applications and Challenges, 7th"

  ```yaml
  - edition: rws-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- signalwacv-2027: no topic for "SIGNAL: Source-Integrated Generative-content Attribution and Labeling"

  ```yaml
  - edition: signalwacv-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- unimug-2027: no topic for "First Workshop on Visual Storytelling with Unified Multimodal Understanding and Generation"

  ```yaml
  - edition: unimug-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- urbanstate-2027: no topic for "Multimodal Urban Sensing and Representation for Autonomous Mobility"

  ```yaml
  - edition: urbanstate-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- wastevision-2027: no topic for "2nd International Workshop on Smart Waste Monitoring (WasteVision 2027)"

  ```yaml
  - edition: wastevision-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- wmac-2027: no topic for "AAAI-27 Workshop on Measuring Collective Intelligence in Agentic Systems"

  ```yaml
  - edition: wmac-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

