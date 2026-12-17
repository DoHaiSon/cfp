# About CFP Tracker

CFP Tracker puts the calls for papers of conferences and workshops on one calendar, with deadline extensions and conference rankings. It is a static site on GitHub Pages, made by [Do Hai Son](https://dohaison.github.io/).

## How the data is made

A scheduled GitHub Actions workflow collects public listings, merges the records of the same event, finds its country, topics and publisher, and joins it with the ranking tables. Every change to a deadline is kept, so the site can show when and how often a date was extended. The pipeline and its tests are in [`pipeline/`](../pipeline), the data model in [DATA_MODEL.md](DATA_MODEL.md).

## Sources

- Calls for papers: EDAS, WikiCFP, OpenReview, EasyChair (pages saved by hand), public deadline lists, [Conference Partner (myhuiban.com)](https://www.myhuiban.com) and the conference websites. See [`docs/sources/`](sources) and, for the research purpose and the basis for using each source, [RESEARCH.md](RESEARCH.md).
- Rankings: the [CORE / ICORE conference portal](https://portal.core.edu.au/conf-ranks/) (ICORE 2026 and CORE 2008 to 2023) and ERA 2010. A conference card shows only the tables that list it.
- Qualis 2012 and MSAR 2014: taken from [conferenceranks.com](http://www.conferenceranks.com/) by B. Schauerte, retrieved on 17 December 2026. Qualis 2012 is the CAPES (Brazil) conference list, ranked A1 to B5. MSAR 2014 is the Microsoft Academic Search field rating of each conference, shown as "Field rating N" and not used in the rank filter. The official copies are no longer online.
- Places: [GeoNames](https://www.geonames.org/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Calendar icons: [Simple Icons](https://simpleicons.org/), under CC0 1.0.

## Add to calendar

Apple Calendar, Google Calendar and Outlook subscribe to the calendar of the conference series, so every date lands at once and later extensions follow. Download .ics saves the dates of one edition as a file.

## Licence

The code is under the [GNU General Public License v3 or later](../LICENSE). The data keeps the terms of its sources. See also the [disclaimer](../DISCLAIMER.md).
