# Source `easychair`: Smart CFP pages saved by hand

Adapter: `pipeline/adapters/easychair_html.py`. Workflow:
`.github/workflows/convert-easychair.yml`. Output:
`data/raw/easychair/<YYYY-MM-DD>.jsonl`.

EasyChair's Terms of Service (section 3.3) forbid accessing the service
through any automated means, so nothing in this repository downloads from
easychair.org. A person opens the pages in a browser and saves them; the
adapter only reads the saved files.

## Adding EasyChair calls

1. Open a Smart CFP page in a browser: the home page
   (`https://easychair.org/cfp/`), "New CFPs", a topic page, a search result,
   or the page of one CFP. On list pages, set "Showing" to "all" first.
2. Save it with `Ctrl+S` (`Cmd+S` on a Mac). "Webpage, HTML only" is enough.
3. Either
   - upload the `.html` files on GitHub to `data/inbox/easychair/` (Add file,
     Upload files) and commit to `master`. The workflow converts them,
     removes them from the inbox and starts normalization. The Monday weekly
     sync also converts any page left in the inbox, and does nothing when it
     is empty. Or
   - run it locally and commit only the result:
     `python -m pipeline.adapters.easychair_html page1.html page2.html`.

## What is read

- **List pages**: each row's acronym (the link to the CFP), name, location,
  submission deadline, start date and topics. The record has
  `extra.partial: true`.
- **One CFP**: title, place and dates, conference web page (`homepage`),
  submission link (`extra.submission_link`), every deadline in the date table
  (abstract, submission, notification, camera ready) and topics.

The id of a record is the CFP's name in its address, in lower case
(`/cfp/ICSPS2027` gives `icsps2027`). A list row and the page of the same CFP
are merged, the page's values first. Uploads on the same day add to that
day's file. `official: true` in `data/taxonomy/sources.yaml`: organizers post
these calls themselves.

Venues held in Vietnam need nothing special: their location reads like
`Hanoi, Viet Nam` and the normalizer resolves the country to `VN`.
