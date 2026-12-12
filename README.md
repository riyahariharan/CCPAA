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

1. Create a dedicated Gmail account for CCPAA journal updates.
2. Create a Google Cloud project owned by that account and enable the Gmail API. Configure the OAuth consent screen for personal use or a limited audience, and request only `https://www.googleapis.com/auth/gmail.modify`. For an External app, use **In Production** for a long-lived refresh token; Google expires refresh tokens after seven days in **Testing**.
3. Create an OAuth client of type **Web application**. Add `https://developers.google.com/oauthplayground` as an authorized redirect URI. In [OAuth Playground](https://developers.google.com/oauthplayground/), open settings, select **Use your own OAuth credentials** and **Offline** access, and enter that client's ID and secret. Authorize the `https://www.googleapis.com/auth/gmail.modify` scope while signed into the dedicated Gmail account. Exchange the code for tokens and copy the **refresh token**. Remove the Playground redirect URI from the client afterward.
4. In the GitHub repository, open Settings, then Secrets and variables, then Actions, and add these repository secrets. Never put tokens or client secrets in the source repository or an issue.

| Secret | Value |
|---|---|
| `JOURNAL_GOOGLE_CLIENT_ID` | OAuth web client ID |
| `JOURNAL_GOOGLE_CLIENT_SECRET` | OAuth web client secret |
| `JOURNAL_GOOGLE_REFRESH_TOKEN` | refresh token from the dedicated Gmail account |
| `JOURNAL_ALLOWED_SENDERS` | addresses allowed to publish, separated by commas |
| `JOURNAL_CODE` | a code word that must appear in the subject, something not easy to guess |

5. Open the Actions tab and run **Journal and site** once by hand to confirm it connects. If any Google OAuth secret is present, the Gmail API is used instead of IMAP.

For a different mailbox or a Gmail account with App Passwords enabled, the older IMAP option is still supported with `JOURNAL_IMAP_USER`, `JOURNAL_IMAP_PASSWORD` (the app password, not the regular account password), and optional `JOURNAL_IMAP_HOST`.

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
- The Gmail API connection marks processed messages as read. If the site commit fails after that, the PDF remains in the workflow checkout but is not published; mark that message unread and rerun the workflow. This is the same recovery procedure as the IMAP connection.
- Directory emails are stored encoded in `src/directory.py` and are never written as plain text into the pages.

## Moving to DreamHost later

The same script works there.

1. Create a journal mailbox on the domain in the DreamHost panel.
2. On the DreamHost server, set up Python with `requirements.txt` and set the same `JOURNAL_*` settings, using the DreamHost mail server for `JOURNAL_IMAP_HOST`.
3. Add a cron job, every 15 minutes, that runs `python tools/2026-12-04-journal-mail.py && python src/build.py` and then copies `site/` into the website folder.
4. Set `BASE`, `EMAIL_USER` and `EMAIL_DOMAIN` in `src/build.py` to the real domain and inbox.
