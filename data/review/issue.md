Updated 2026-12-17T06:02:31Z.

**889** entries in the queue, **52** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country unknown (32 new)

- aaaaccounting-2027: country unknown for "" (no location given)

  ```yaml
  - edition: aaaaccounting-2027
    country:   # ?
    city: 
  ```

- aaal-2027: country unknown for "" (no location given)

  ```yaml
  - edition: aaal-2027
    country:   # ?
    city: 
  ```

- acr-2027: country unknown for "" (no location given)

  ```yaml
  - edition: acr-2027
    country:   # ?
    city: 
  ```

- aejmc-2027: country unknown for "" (no location given)

  ```yaml
  - edition: aejmc-2027
    country:   # ?
    city: 
  ```

- aera-2027: country unknown for "" (no location given)

  ```yaml
  - edition: aera-2027
    country:   # ?
    city: 
  ```

- aib-2027: country unknown for "" (no location given)

  ```yaml
  - edition: aib-2027
    country:   # ?
    city: 
  ```

- alea-2027: country unknown for "" (no location given)

  ```yaml
  - edition: alea-2027
    country:   # ?
    city: 
  ```

- apaconvention-2027: country unknown for "" (no location given)

  ```yaml
  - edition: apaconvention-2027
    country:   # ?
    city: 
  ```

- appam-2027: country unknown for "" (no location given)

  ```yaml
  - edition: appam-2027
    country:   # ?
    city: 
  ```

- aps-2027: country unknown for "" (no location given)

  ```yaml
  - edition: aps-2027
    country:   # ?
    city: 
  ```

- apsa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: apsa-2027
    country:   # ?
    city: 
  ```

- asaannualmeeting-2027: country unknown for "" (no location given)

  ```yaml
  - edition: asaannualmeeting-2027
    country:   # ?
    city: 
  ```

- asis-t-2027: country unknown for "" (no location given)

  ```yaml
  - edition: asis-t-2027
    country:   # ?
    city: 
  ```

- assa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: assa-2027
    country:   # ?
    city: 
  ```

- conll-2027: country unknown for "" (no location given)

  ```yaml
  - edition: conll-2027
    country:   # ?
    city: 
  ```

- cpdp-2027: country unknown for "" (no location given)

  ```yaml
  - edition: cpdp-2027
    country:   # ?
    city: 
  ```

- dh-2027: country unknown for "" (no location given)

  ```yaml
  - edition: dh-2027
    country:   # ?
    city: 
  ```

- edulearn-2027: country unknown for "" (no location given)

  ```yaml
  - edition: edulearn-2027
    country:   # ?
    city: 
  ```

- eeaesem-2027: country unknown for "" (no location given)

  ```yaml
  - edition: eeaesem-2027
    country:   # ?
    city: 
  ```

- euram-2027: country unknown for "" (no location given)

  ```yaml
  - edition: euram-2027
    country:   # ?
    city: 
  ```

- fma-2027: country unknown for "" (no location given)

  ```yaml
  - edition: fma-2027
    country:   # ?
    city: 
  ```

- iamcr-2027: country unknown for "" (no location given)

  ```yaml
  - edition: iamcr-2027
    country:   # ?
    city: 
  ```

- iceri-2027: country unknown for "" (no location given)

  ```yaml
  - edition: iceri-2027
    country:   # ?
    city: 
  ```

- iconference-2027: country unknown for "" (no location given)

  ```yaml
  - edition: iconference-2027
    country:   # ?
    city: 
  ```

- inted-2027: country unknown for "" (no location given)

  ```yaml
  - edition: inted-2027
    country:   # ?
    city: 
  ```

- isa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: isa-2027
    country:   # ?
    city: 
  ```

- lsa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: lsa-2027
    country:   # ?
    city: 
  ```

- mpsa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: mpsa-2027
    country:   # ?
    city: 
  ```

- nca-2027: country unknown for "" (no location given)

  ```yaml
  - edition: nca-2027
    country:   # ?
    city: 
  ```

- res-2027: country unknown for "" (no location given)

  ```yaml
  - edition: res-2027
    country:   # ?
    city: 
  ```

- spsp-2027: country unknown for "" (no location given)

  ```yaml
  - edition: spsp-2027
    country:   # ?
    city: 
  ```

- wfa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: wfa-2027
    country:   # ?
    city: 
  ```

### Possible duplicate (20 new)

- AITC (official:aitc-2027) and AITC (openreview:AITC/2027/Auto_Track) share only the acronym_year signal

  ```yaml
  - same: [official:aitc-2027, openreview:AITC/2027/Auto_Track]
  # or, when they are different events:
  - different: [official:aitc-2027, openreview:AITC/2027/Auto_Track]
  ```

- CodeMates (official:codemates-2027) and BeyondFacts (openreview:ACM.org/TheWebConf/2027/Workshop/BeyondFacts) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/BeyondFacts]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/BeyondFacts]
  ```

- CodeMates (official:codemates-2027) and GMLLM (openreview:ACM.org/TheWebConf/2027/Workshop/GMLLM) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/GMLLM]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/GMLLM]
  ```

- CodeMates (official:codemates-2027) and GreenWeb (openreview:ACM.org/TheWebConf/2027/Workshop/GreenWeb) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/GreenWeb]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/GreenWeb]
  ```

- CodeMates (official:codemates-2027) and IDEA (openreview:ACM.org/TheWebConf/2027/Workshop/IDEA) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/IDEA]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/IDEA]
  ```

- CodeMates (official:codemates-2027) and TheWebConf (openreview:ACM.org/TheWebConf/2027/Conference_Short_Papers) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Conference_Short_Papers]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Conference_Short_Papers]
  ```

- CodeMates (official:codemates-2027) and WWW (openreview:ACM.org/TheWebConf/2027/Conference_Long_Papers) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Conference_Long_Papers]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Conference_Long_Papers]
  ```

- CodeMates (official:codemates-2027) and WebAndTheCity (openreview:ACM.org/TheWebConf/2027/Workshop/WebAndTheCity) share only the host signal

  ```yaml
  - same: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/WebAndTheCity]
  # or, when they are different events:
  - different: [official:codemates-2027, openreview:ACM.org/TheWebConf/2027/Workshop/WebAndTheCity]
  ```

- GUC (official:guc-2027) and ICLR (openreview:ICLR.cc/2027/BlogPosts) share only the host signal

  ```yaml
  - same: [official:guc-2027, openreview:ICLR.cc/2027/BlogPosts]
  # or, when they are different events:
  - different: [official:guc-2027, openreview:ICLR.cc/2027/BlogPosts]
  ```

- ICCCI (official:iccci-2027) and ICCCI (wikicfp:201551) share only the acronym_year signal

  ```yaml
  - same: [official:iccci-2027, wikicfp:201551]
  # or, when they are different events:
  - different: [official:iccci-2027, wikicfp:201551]
  ```

- ICIP (official:icip-2027) and SIPO (wikicfp:199836) share only the name signal

  ```yaml
  - same: [official:icip-2027, wikicfp:199836]
  # or, when they are different events:
  - different: [official:icip-2027, wikicfp:199836]
  ```

- ICLR (aideadlines:iclr27) and GUC (official:guc-2027) share only the host signal

  ```yaml
  - same: [aideadlines:iclr27, official:guc-2027]
  # or, when they are different events:
  - different: [aideadlines:iclr27, official:guc-2027]
  ```

- ICLR (ccfddl:iclr27) and GUC (official:guc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:iclr27, official:guc-2027]
  # or, when they are different events:
  - different: [ccfddl:iclr27, official:guc-2027]
  ```

- ICPR (official:icpr-2027) and ICPRS (wikicfp:191886) share only the name signal

  ```yaml
  - same: [official:icpr-2027, wikicfp:191886]
  # or, when they are different events:
  - different: [official:icpr-2027, wikicfp:191886]
  ```

- ICSE (ccfddl:icse27) and ICSECS (official:icsecs-2027) share only the name signal

  ```yaml
  - same: [ccfddl:icse27, official:icsecs-2027]
  # or, when they are different events:
  - different: [ccfddl:icse27, official:icsecs-2027]
  ```

- IEEE Humanoids (official:humanoids-2026) and IEEE IROS (openreview:IEEE.org/IROS/2026/Workshop/SRW) share only the host signal

  ```yaml
  - same: [official:humanoids-2026, openreview:IEEE.org/IROS/2026/Workshop/SRW]
  # or, when they are different events:
  - different: [official:humanoids-2026, openreview:IEEE.org/IROS/2026/Workshop/SRW]
  ```

- IJCSITCE (official:ijcsitce-2026) and IJE (wikicfp:200354) share only the host signal

  ```yaml
  - same: [official:ijcsitce-2026, wikicfp:200354]
  # or, when they are different events:
  - different: [official:ijcsitce-2026, wikicfp:200354]
  ```

- IJE (official:ije-2026) and IJCSITCE (wikicfp:191400) share only the host signal

  ```yaml
  - same: [official:ije-2026, wikicfp:191400]
  # or, when they are different events:
  - different: [official:ije-2026, wikicfp:191400]
  ```

- WWW (aideadlines:www27) and CodeMates (official:codemates-2027) share only the host signal

  ```yaml
  - same: [aideadlines:www27, official:codemates-2027]
  # or, when they are different events:
  - different: [aideadlines:www27, official:codemates-2027]
  ```

- WWW (ccfddl:www27) and CodeMates (official:codemates-2027) share only the host signal

  ```yaml
  - same: [ccfddl:www27, official:codemates-2027]
  # or, when they are different events:
  - different: [ccfddl:www27, official:codemates-2027]
  ```

