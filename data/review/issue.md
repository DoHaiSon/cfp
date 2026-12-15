Updated 2026-12-15T22:38:21Z.

> [!WARNING]
> Quality limits crossed: New possible duplicates (31)

**833** entries in the queue, **45** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (1 new)

- icdar-2027: country ambiguous for "Shivakumara Palaiahnakote, UK" (the location names more than one country)

  ```yaml
  - edition: icdar-2027
    country:   # GB, MY
    city: Shivakumara Palaiahnakote
  ```

### Country unknown (10 new)

- case-2027: country unknown for "" (no location given)

  ```yaml
  - edition: case-2027
    country:   # ?
    city: 
  ```

- ccta-2027: country unknown for "" (no location given)

  ```yaml
  - edition: ccta-2027
    country:   # ?
    city: 
  ```

- esop-2027: country unknown for "" (no location given)

  ```yaml
  - edition: esop-2027
    country:   # ?
    city: 
  ```

- fusion-2027: country unknown for "" (no location given)

  ```yaml
  - edition: fusion-2027
    country:   # ?
    city: 
  ```

- hotnets-2027: country unknown for "" (no location given)

  ```yaml
  - edition: hotnets-2027
    country:   # ?
    city: 
  ```

- iccs-2027: country unknown for "" (no location given)

  ```yaml
  - edition: iccs-2027
    country:   # ?
    city: 
  ```

- icsa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: icsa-2027
    country:   # ?
    city: 
  ```

- itcs-2027: country unknown for "" (no location given)

  ```yaml
  - edition: itcs-2027
    country:   # ?
    city: 
  ```

- itw-2027: country unknown for "" (no location given)

  ```yaml
  - edition: itw-2027
    country:   # ?
    city: 
  ```

- radariet-2027: country unknown for "" (no location given)

  ```yaml
  - edition: radariet-2027
    country:   # ?
    city: 
  ```

### Possible duplicate (31 new)

- ARIN (official:arin-2027) and DMAP (wikicfp:195438) share only the host signal

  ```yaml
  - same: [official:arin-2027, wikicfp:195438]
  # or, when they are different events:
  - different: [official:arin-2027, wikicfp:195438]
  ```

- ARIN (official:arin-2027) and ICIAR (wikicfp:204895) share only the name signal

  ```yaml
  - same: [official:arin-2027, wikicfp:204895]
  # or, when they are different events:
  - different: [official:arin-2027, wikicfp:204895]
  ```

- ARIN (official:arin-2027) and ICOAI (wikicfp:204771) share only the name signal

  ```yaml
  - same: [official:arin-2027, wikicfp:204771]
  # or, when they are different events:
  - different: [official:arin-2027, wikicfp:204771]
  ```

- ARIN (official:arin-2027) and ICOAI--ESCI (wikicfp:204770) share only the name signal

  ```yaml
  - same: [official:arin-2027, wikicfp:204770]
  # or, when they are different events:
  - different: [official:arin-2027, wikicfp:204770]
  ```

- CGI (ccfddl:cgi27) and CASA (official:casa-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cgi27, official:casa-2027]
  # or, when they are different events:
  - different: [ccfddl:cgi27, official:casa-2027]
  ```

- CVC (ccfddl:cvc27) and FTC (official:ftc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cvc27, official:ftc-2027]
  # or, when they are different events:
  - different: [ccfddl:cvc27, official:ftc-2027]
  ```

- DMAP (official:dmap-2027) and ARIN (wikicfp:191883) share only the host signal

  ```yaml
  - same: [official:dmap-2027, wikicfp:191883]
  # or, when they are different events:
  - different: [official:dmap-2027, wikicfp:191883]
  ```

- ESOP (official:esop-2027) and TACAS (openreview:etaps.org/TACAS/2027/Conference_AE) share only the host signal

  ```yaml
  - same: [official:esop-2027, openreview:etaps.org/TACAS/2027/Conference_AE]
  # or, when they are different events:
  - different: [official:esop-2027, openreview:etaps.org/TACAS/2027/Conference_AE]
  ```

- ETAPS (ccfddl:etaps27) and ESOP (official:esop-2027) share only the host signal

  ```yaml
  - same: [ccfddl:etaps27, official:esop-2027]
  # or, when they are different events:
  - different: [ccfddl:etaps27, official:esop-2027]
  ```

- FTC (official:ftc-2027) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [official:ftc-2027, wikicfp:203996]
  # or, when they are different events:
  - different: [official:ftc-2027, wikicfp:203996]
  ```

- ICAIBD (official:icaibd-2027) and AIBD (wikicfp:194249) share only the name signal

  ```yaml
  - same: [official:icaibd-2027, wikicfp:194249]
  # or, when they are different events:
  - different: [official:icaibd-2027, wikicfp:194249]
  ```

- ICC (ccfddl:icc27) and IEEE ICC / WS 4S-Net (official:iccws4snet-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icc27, official:iccws4snet-2027]
  # or, when they are different events:
  - different: [ccfddl:icc27, official:iccws4snet-2027]
  ```

- ICC (ccfddl:icc27) and INFOCOM (official:infocom-2027) share only the name signal

  ```yaml
  - same: [ccfddl:icc27, official:infocom-2027]
  # or, when they are different events:
  - different: [ccfddl:icc27, official:infocom-2027]
  ```

- ICCCI (official:iccci-f0f6-2027) and ICCCI (wikicfp:204350) share only the acronym_year signal

  ```yaml
  - same: [official:iccci-f0f6-2027, wikicfp:204350]
  # or, when they are different events:
  - different: [official:iccci-f0f6-2027, wikicfp:204350]
  ```

- ICCCI (official:iccci-f0f6-2027) and ICCCM (wikicfp:203169) share only the name signal

  ```yaml
  - same: [official:iccci-f0f6-2027, wikicfp:203169]
  # or, when they are different events:
  - different: [official:iccci-f0f6-2027, wikicfp:203169]
  ```

- ICCCI (official:iccci-f0f6-2027) and ICCCM--EI (wikicfp:203170) share only the name signal

  ```yaml
  - same: [official:iccci-f0f6-2027, wikicfp:203170]
  # or, when they are different events:
  - different: [official:iccci-f0f6-2027, wikicfp:203170]
  ```

- ICCCI--EI (official:iccciei-2027) and ICCCM (wikicfp:203169) share only the name signal

  ```yaml
  - same: [official:iccciei-2027, wikicfp:203169]
  # or, when they are different events:
  - different: [official:iccciei-2027, wikicfp:203169]
  ```

- ICCCI--EI (official:iccciei-2027) and ICCCM--EI (wikicfp:203170) share only the name signal

  ```yaml
  - same: [official:iccciei-2027, wikicfp:203170]
  # or, when they are different events:
  - different: [official:iccciei-2027, wikicfp:203170]
  ```

- ICCS (official:iccs-2027) and IC2S2 (openreview:IC2S2.org/2027/Conference) share only the name signal

  ```yaml
  - same: [official:iccs-2027, openreview:IC2S2.org/2027/Conference]
  # or, when they are different events:
  - different: [official:iccs-2027, openreview:IC2S2.org/2027/Conference]
  ```

- ICSEEA (edas:35483) and ICRAMET (official:icramet-2027) share only the host signal

  ```yaml
  - same: [edas:35483, official:icramet-2027]
  # or, when they are different events:
  - different: [edas:35483, official:icramet-2027]
  ```

- IJCAI (ccfddl:ijcai27) and ARIN (official:arin-2027) share only the name signal

  ```yaml
  - same: [ccfddl:ijcai27, official:arin-2027]
  # or, when they are different events:
  - different: [ccfddl:ijcai27, official:arin-2027]
  ```

- INFOCOM (ccfddl:infocom27) and ICC (official:icc-2027) share only the name signal

  ```yaml
  - same: [ccfddl:infocom27, official:icc-2027]
  # or, when they are different events:
  - different: [ccfddl:infocom27, official:icc-2027]
  ```

- ISPR (official:ispr-2027) and ICSIP (wikicfp:203042) share only the name signal

  ```yaml
  - same: [official:ispr-2027, wikicfp:203042]
  # or, when they are different events:
  - different: [official:ispr-2027, wikicfp:203042]
  ```

- ISPR (official:ispr-2027) and ISIP (wikicfp:204546) share only the name signal

  ```yaml
  - same: [official:ispr-2027, wikicfp:204546]
  # or, when they are different events:
  - different: [official:ispr-2027, wikicfp:204546]
  ```

- ISPR (official:ispr-2027) and SIPM (wikicfp:194359) share only the name signal

  ```yaml
  - same: [official:ispr-2027, wikicfp:194359]
  # or, when they are different events:
  - different: [official:ispr-2027, wikicfp:194359]
  ```

- ISPR (official:ispr-2027) and SIPO (wikicfp:199836) share only the name signal

  ```yaml
  - same: [official:ispr-2027, wikicfp:199836]
  # or, when they are different events:
  - different: [official:ispr-2027, wikicfp:199836]
  ```

- IntelliSys (ccfddl:intellisys27) and FTC (official:ftc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:intellisys27, official:ftc-2027]
  # or, when they are different events:
  - different: [ccfddl:intellisys27, official:ftc-2027]
  ```

- NATAP (official:natap-2027) and NATP (wikicfp:192618) share only the name signal

  ```yaml
  - same: [official:natap-2027, wikicfp:192618]
  # or, when they are different events:
  - different: [official:natap-2027, wikicfp:192618]
  ```

- NBIoT (official:nbiot-2027) and NMCO (wikicfp:194910) share only the host signal

  ```yaml
  - same: [official:nbiot-2027, wikicfp:194910]
  # or, when they are different events:
  - different: [official:nbiot-2027, wikicfp:194910]
  ```

- NMCO (official:nmco-2027) and NBIoT (wikicfp:191267) share only the host signal

  ```yaml
  - same: [official:nmco-2027, wikicfp:191267]
  # or, when they are different events:
  - different: [official:nmco-2027, wikicfp:191267]
  ```

- SAI (ccfddl:computing27) and FTC (official:ftc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:computing27, official:ftc-2027]
  # or, when they are different events:
  - different: [ccfddl:computing27, official:ftc-2027]
  ```

### Publisher ambiguous (2 new)

- ase-2027: several publishers named in "IEEE/ACM International Conference on Automated Software Engineering"

  ```yaml
  - edition: ase-2027
    publisher: IEEE
  ```

- icse-2027: several publishers named in "IEEE/ACM International Conference on Software Engineering"

  ```yaml
  - edition: icse-2027
    publisher: IEEE
  ```

### Topics unknown (1 new)

- woot-2027: no topic for "USENIX WOOT Conference on Offensive Technologies"

  ```yaml
  - edition: woot-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

