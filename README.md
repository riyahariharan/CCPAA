# CCPAA website

Static site for the California Consumer Protection Attorneys Association. `src/build.py` writes the
pages into `site/`. The GitHub workflow in `.github/workflows/` publishes it to GitHub Pages and
turns emailed PDFs into Journal updates.

## Folders

- `src/` holds the page text (`content.py`), directory listings (`directory.py`), logo and map drawing (`brand.py`), the generator (`build.py`), and Journal updates (`journal/`).
- `site/assets/` holds styles, scripts, fonts and images. `src/data/` holds the California ZIP table the directory search uses.
- `tools/` holds the journal email script and the checks.

Build locally with `pip install -r requirements.txt`, then `python src/build.py`. Run
`python src/build.py preview` for a copy you can open straight from disk in `local-preview/`.

## Attorney Directory (turned off)

The directory page is turned off for launch. Its listings (`src/directory.py`), ZIP table
(`src/data/ca-zips.js`), styles and scripts all stay in the repository. To bring it back, set
`DIRECTORY_ON = True` near the top of `src/build.py` and push. The page comes back along with the
menu link, the homepage search, the footer links, the membership perk and the listing request section.

## Putting the demo on GitHub Pages

1. Create a GitHub repository and push these files to its `main` branch.
2. In the repository, open Settings, then Pages, and set Source to **GitHub Actions**.
3. Pushing to `main` builds and publishes the site. The address appears on the Pages settings screen.

## Email publishing for the Journal

### One-time setup

1. Create a Gmail account just for this, for example a new address for CCPAA journal updates.
2. In that Google account, turn on 2-Step Verification, then create an **App password** (Google Account, Security, App passwords). Copy the 16-character password.
3. In the GitHub repository, open Settings, then Secrets and variables, then Actions, and add these repository secrets.

| Secret | Value |
|---|---|
| `JOURNAL_IMAP_USER` | the Gmail address |
| `JOURNAL_IMAP_PASSWORD` | the app password from step 2 |
| `JOURNAL_ALLOWED_SENDERS` | addresses allowed to publish, separated by commas |
| `JOURNAL_CODE` | a code word that must appear in the subject, something not easy to guess |
| `JOURNAL_IMAP_HOST` | leave out for Gmail, or the mail server name for another provider |

4. Open the Actions tab and run **Journal and site** once by hand to confirm it signs in.

### Sending an update

Email the journal address from an approved address.

- **Subject** is the code word followed by the title, for example `[code] New lemon law changes for 2027`.
- **First paragraph** of the message becomes the summary.
- **A line starting "Topics"** sets the topics, separated by commas, for example `Topics: Lemon law, Legislation`.
- **Attach the PDF** (up to 20 MB).

The workflow checks the inbox every 15 minutes. GitHub often starts scheduled runs late, so allow
up to about half an hour. The update gets its own page under the Journal, and its text becomes
searchable.

To take an update down, send a subject of the code word followed by `Remove` and the title, for
example `[code] Remove New lemon law changes for 2027`.

Emails from other addresses, emails without the code word, emails the mail server marked as
forged, and emails without a PDF are skipped and marked as read. The workflow logs never show
sender addresses, because logs on a public repository are public.

### Notes

- GitHub pauses scheduled workflows in a public repository after 60 days with no commits. Any push, or any published update, keeps it running. The Actions tab has a button to turn it back on.
- Directory emails are stored encoded in `src/directory.py` and are never written as plain text into the pages.

## Moving to DreamHost later

The same script works there.

1. Create a journal mailbox on the domain in the DreamHost panel.
2. On the DreamHost server, set up Python with `requirements.txt` and set the same `JOURNAL_*` settings, using the DreamHost mail server for `JOURNAL_IMAP_HOST`.
3. Add a cron job, every 15 minutes, that runs `python tools/2026-12-04-journal-mail.py && python src/build.py` and then copies `site/` into the website folder.
4. Set `BASE`, `EMAIL_USER` and `EMAIL_DOMAIN` in `src/build.py` to the real domain and inbox.
