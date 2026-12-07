# Journal updates from email

`tools/journal_mail.py` adds a file here for every PDF update emailed to the journal inbox.

- `entries/` holds one JSON file per update: title, date, summary, topics, and the text pulled from the PDF for search.
- `pdfs/` holds the PDFs themselves.

`src/build.py` reads both folders and builds a page for each update under `news/`, plus the search index the Journal page uses. To remove an update by hand, delete its JSON and PDF and rebuild.
