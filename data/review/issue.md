Updated 2026-12-15T23:01:18Z.

**834** entries in the queue, **10** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Possible duplicate (9 new)

- ACM--CFP--RobCE (official:cfprobce-2027) and ICCRE (wikicfp:201690) share only the name signal

  ```yaml
  - same: [official:cfprobce-2027, wikicfp:201690]
  # or, when they are different events:
  - different: [official:cfprobce-2027, wikicfp:201690]
  ```

- AITC (official:aitcei-2027) and AITC (openreview:AITC/2027/Auto_Track) share only the acronym_year signal

  ```yaml
  - same: [official:aitcei-2027, openreview:AITC/2027/Auto_Track]
  # or, when they are different events:
  - different: [official:aitcei-2027, openreview:AITC/2027/Auto_Track]
  ```

- AITC (openreview:AITC/2027/Auto_Track) and AITC (wikicfp:202562) share only the acronym_year signal

  ```yaml
  - same: [openreview:AITC/2027/Auto_Track, wikicfp:202562]
  # or, when they are different events:
  - different: [openreview:AITC/2027/Auto_Track, wikicfp:202562]
  ```

- ICCCBDA (official:icccbda-2027) and ICCBDC (wikicfp:204175) share only the name signal

  ```yaml
  - same: [official:icccbda-2027, wikicfp:204175]
  # or, when they are different events:
  - different: [official:icccbda-2027, wikicfp:204175]
  ```

- ICCCR (official:icccrei-2027) and ICCCV (wikicfp:201703) share only the name signal

  ```yaml
  - same: [official:icccrei-2027, wikicfp:201703]
  # or, when they are different events:
  - different: [official:icccrei-2027, wikicfp:201703]
  ```

- ICCCR (official:icccrei-2027) and SPIE ICCCV (wikicfp:201702) share only the name signal

  ```yaml
  - same: [official:icccrei-2027, wikicfp:201702]
  # or, when they are different events:
  - different: [official:icccrei-2027, wikicfp:201702]
  ```

- ICCCV (official:icccv-2027) and ICCCR (wikicfp:201229) share only the name signal

  ```yaml
  - same: [official:icccv-2027, wikicfp:201229]
  # or, when they are different events:
  - different: [official:icccv-2027, wikicfp:201229]
  ```

- IEEE ICRCA (official:icrca-2027) and ICCAR (wikicfp:200296) share only the name signal

  ```yaml
  - same: [official:icrca-2027, wikicfp:200296]
  # or, when they are different events:
  - different: [official:icrca-2027, wikicfp:200296]
  ```

- Springer ICMLSC (official:springericmlsc-2027) and MLSC (wikicfp:191787) share only the name signal

  ```yaml
  - same: [official:springericmlsc-2027, wikicfp:191787]
  # or, when they are different events:
  - different: [official:springericmlsc-2027, wikicfp:191787]
  ```

### Rank ambiguous (1 new)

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

