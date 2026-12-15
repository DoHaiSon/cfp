Updated 2026-12-15T15:13:54Z.

> [!WARNING]
> Quality limits crossed: Editions with at least one topic (79.7%), Editions joined to a ranking (series listed in ICORE only) (80.0%)

**71** entries in the queue, **7** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Rank ambiguous (7 new)

- CISIS (cisis) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: several rows share the acronym and no title is close enough

  ```yaml
  - series: cisis
    ranking:
      ICORE2026: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2023: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2021: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2020: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2018: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2017: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2014: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      CORE2013: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
      ERA2010: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "Computational Intelligence in Security for Information Systems"}
      # or: none
  ```

- IEEE DySPAN (dyspan) in CORE2018, CORE2017, CORE2014, CORE2013, CORE2008: the acronym matches but the titles are very different

  ```yaml
  - series: dyspan
    ranking:
      CORE2018: {acronym: "DYSPAN", title: "IEEE Dynamic Spectrum Access Networks"}
      # or: none
      CORE2017: {acronym: "DYSPAN", title: "IEEE Dynamic Spectrum Access Networks"}
      # or: none
      CORE2014: {acronym: "DYSPAN", title: "IEEE Dynamic Spectrum Access Networks"}
      # or: none
      CORE2013: {acronym: "DYSPAN", title: "IEEE Dynamic Spectrum Access Networks"}
      # or: none
      CORE2008: {acronym: "DYSPAN", title: "IEEE Dynamic Spectrum Access Networks"}
      # or: none
  ```

- IEEE SEA (sea) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: sea
    ranking:
      ICORE2026: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2023: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2021: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2020: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2018: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2017: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2014: {acronym: "SEA", title: "IASTED International Conference on Software Engineering and Applications"}
      # or {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      CORE2013: {acronym: "SEA", title: "IASTED International Conference on Software Engineering and Applications"}
      # or {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
      ERA2010: {acronym: "SEA", title: "International Symposium on Experimental Algorithms"}
      # or: none
  ```

- ISPR (ispr) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: ispr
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

- PSC (psc) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: psc
    ranking:
      ICORE2026: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2023: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2021: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2020: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2018: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2017: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2014: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      CORE2013: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
      ERA2010: {acronym: "PSC", title: "Prague Stringology Conference"}
      # or: none
  ```

- SAS (sas) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: sas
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

- SCC (scc) in ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: scc
    ranking:
      ERA2010: {acronym: "SCC", title: "Southern Conference on Computing"}
      # or: none
  ```

