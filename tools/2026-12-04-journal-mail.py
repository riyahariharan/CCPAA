"""Publish Journal PDF updates sent by email.

Checks the journal inbox for unread email. An email is published when all of these hold:
  * it comes from an address in JOURNAL_ALLOWED_SENDERS,
  * the subject contains the code word in JOURNAL_CODE,
  * it has a PDF attached.

How the email becomes an update:
  * subject (minus the code word)   -> title
  * first paragraph of the message  -> summary
  * a line starting "Topics"        -> topics, separated by commas
  * the PDF                         -> the update itself, and its text is indexed for search

A subject of "<code> Remove <title>" takes an update down instead.

Each processed email is marked as read. New updates are written to src/journal/; run
src/build.py afterwards to publish them. Nothing here prints sender addresses, because the logs
of a public GitHub repository are public.

Settings come from environment variables:
  JOURNAL_IMAP_HOST (default imap.gmail.com), JOURNAL_IMAP_PORT (993), JOURNAL_IMAP_USER,
  JOURNAL_IMAP_PASSWORD, JOURNAL_IMAP_FOLDER (INBOX), JOURNAL_ALLOWED_SENDERS (comma separated),
  JOURNAL_CODE.

Alternatively set JOURNAL_GOOGLE_CLIENT_ID, JOURNAL_GOOGLE_CLIENT_SECRET, and
JOURNAL_GOOGLE_REFRESH_TOKEN to use Gmail's OAuth API. OAuth takes precedence over IMAP.

Local test without a mailbox:  python3 tools/2026-12-04-journal-mail.py --eml message.eml [...]
"""
import argparse
import base64
import datetime
import email
import email.policy
import email.utils
import hashlib
import imaplib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib import parse, request
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
JOURNAL = ROOT / "src/journal"
ENTRIES, PDFS = JOURNAL / "entries", JOURNAL / "pdfs"
LA = ZoneInfo("America/Los_Angeles")
MAX_PDF = 20 * 1024 * 1024
MAX_TEXT = 40000


def settings():
    allowed = {a.strip().lower() for a in os.environ.get("JOURNAL_ALLOWED_SENDERS", "").split(",") if a.strip()}
    get = lambda k, d="": os.environ.get(k, "").strip() or d  # an unset GitHub secret arrives as ""
    return {
        "host": get("JOURNAL_IMAP_HOST", "imap.gmail.com"),
        "port": int(get("JOURNAL_IMAP_PORT", "993")),
        "user": get("JOURNAL_IMAP_USER"),
        "password": os.environ.get("JOURNAL_IMAP_PASSWORD", ""),
        "folder": get("JOURNAL_IMAP_FOLDER", "INBOX"),
        "allowed": allowed,
        "code": os.environ.get("JOURNAL_CODE", "").strip(),
        "google_client_id": get("JOURNAL_GOOGLE_CLIENT_ID"),
        "google_client_secret": os.environ.get("JOURNAL_GOOGLE_CLIENT_SECRET", ""),
        "google_refresh_token": os.environ.get("JOURNAL_GOOGLE_REFRESH_TOKEN", ""),
    }


# ------------------------------------------------------------------ reading the email

def slugify(text, limit=70):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if len(t) > limit:
        t = t[:limit].rsplit("-", 1)[0]
    return t or "update"


def strip_code(subject, code):
    """The subject without the code word, or None if the code word isn't there."""
    if not code:
        return None
    pat = re.compile(r"[\[\(]?\s*" + re.escape(code) + r"\s*[\]\)]?\s*[:\-]?\s*", re.I)
    if not pat.search(subject):
        return None
    rest = pat.sub(" ", subject, count=1)
    return re.sub(r"^(re|fwd?)\s*:\s*", "", " ".join(rest.split()), flags=re.I).strip(" -:")


def body_text(msg):
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    text = part.get_content()
    if part.get_content_type() == "text/html":
        text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
        text = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", text)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"&nbsp;", " ", text)
    return text


def read_body(text):
    """Returns (summary, topics). Stops at a signature or quoted reply."""
    keep = []
    for line in text.replace("\r", "").split("\n"):
        if line.strip() in ("--", "-- ") or re.match(r"^\s*On .+ wrote:\s*$", line) or line.startswith(">"):
            break
        keep.append(line)
    topics, lines = [], []
    for line in keep:
        m = re.match(r"^\s*topics?\s*[:\-]\s*(.+)$", line, re.I)
        if m and not topics:
            topics = [t.strip(" .") for t in re.split(r"[,;]", m.group(1)) if t.strip(" .")]
        else:
            lines.append(line)
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", "\n".join(lines)) if p.strip()]
    summary = paras[0] if paras else ""
    if len(summary) > 400:
        summary = summary[:400].rsplit(" ", 1)[0].rstrip(",;") + "…"
    seen, uniq = set(), []
    for t in topics:
        if t.lower() not in seen:
            seen.add(t.lower())
            uniq.append(t[:60])
    return summary, uniq[:8]


def pdf_attachment(msg):
    for part in msg.iter_attachments():
        name = part.get_filename() or ""
        if part.get_content_type() == "application/pdf" or name.lower().endswith(".pdf"):
            data = part.get_payload(decode=True) or b""
            if data.startswith(b"%PDF-") and len(data) <= MAX_PDF:
                return name, data
    return None, None


def pdf_text(path):
    try:
        from pypdf import PdfReader
        r = PdfReader(str(path))
        text = " ".join((pg.extract_text() or "") for pg in r.pages)
        return " ".join(text.split())[:MAX_TEXT], len(r.pages)
    except Exception as e:  # a PDF that can't be read is still published, just without full-text search
        print(f"  note: couldn't read text from the PDF ({type(e).__name__})")
        return "", None


def sender_ok(msg, allowed):
    _, addr = email.utils.parseaddr(str(msg.get("From", "")))
    return addr.lower() in allowed


def passes_auth(msg):
    """Rejects mail the receiving server marked as forged (DMARC fail, or SPF and DKIM both fail)."""
    results = " ".join(str(h) for h in msg.get_all("Authentication-Results", []) or []).lower()
    if not results:
        return True
    if "dmarc=fail" in results:
        return False
    return not ("spf=fail" in results and "dkim=fail" in results)


def sent_date(msg):
    try:
        d = email.utils.parsedate_to_datetime(str(msg.get("Date")))
        return d.astimezone(LA).date()
    except Exception:
        return datetime.datetime.now(LA).date()


# ------------------------------------------------------------------ the journal store

def entries():
    out = []
    for f in sorted(ENTRIES.glob("*.json")):
        x = json.loads(f.read_text())
        x["_file"] = f
        out.append(x)
    return out


def taken_slugs():
    sys.path.insert(0, str(ROOT / "src"))
    try:
        from content import POSTS
        posts = {p["slug"] for p in POSTS}
    except Exception:
        posts = set()
    return posts | {x["slug"] for x in entries()}


def add(title, summary, topics, date, pdf_name, data):
    digest = hashlib.sha256(data).hexdigest()
    for x in entries():
        if x.get("sha256") == digest:
            return "skipped", f"this PDF is already published as \"{x['title']}\""
    if not title:
        title = re.sub(r"[-_]+", " ", Path(pdf_name or "update").stem).strip().capitalize() or "Update"
    base, slug, n = slugify(title), slugify(title), 2
    taken = taken_slugs()
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    ENTRIES.mkdir(parents=True, exist_ok=True)
    PDFS.mkdir(parents=True, exist_ok=True)
    pdf = f"{slug}.pdf"
    (PDFS / pdf).write_bytes(data)
    text, pages = pdf_text(PDFS / pdf)
    if not summary:
        summary = (text[:240].rsplit(" ", 1)[0] + "…") if text else "A PDF update from the association."
    entry = {"slug": slug, "title": title, "date": date.isoformat(), "summary": summary, "topics": topics,
             "pdf": pdf, "pages": pages, "sha256": digest, "text": text,
             "added": datetime.datetime.now(LA).isoformat(timespec="seconds")}
    (ENTRIES / f"{date.isoformat()}-{slug}.json").write_text(json.dumps(entry, ensure_ascii=False, indent=1) + "\n")
    return "added", f"\"{title}\" ({slug})"


def remove(what):
    key = what.strip().lower()
    for x in entries():
        if key in (x["slug"].lower(), x["title"].lower(), slugify(what)):
            x["_file"].unlink()
            (PDFS / x["pdf"]).unlink(missing_ok=True)
            return "removed", f"\"{x['title']}\" ({x['slug']})"
    return "skipped", "no published update has that title"


def handle(msg, cfg):
    if not sender_ok(msg, cfg["allowed"]):
        return "skipped", "sender is not on the approved list"
    if not passes_auth(msg):
        return "skipped", "the receiving server flagged this email as forged"
    rest = strip_code(str(msg.get("Subject", "")), cfg["code"])
    if rest is None:
        return "skipped", "subject is missing the code word"
    m = re.match(r"^(remove|delete|take down)\b\s*[:\-]?\s*(.+)$", rest, re.I)
    if m:
        return remove(m.group(2))
    name, data = pdf_attachment(msg)
    if not data:
        return "skipped", "no PDF attached (or it was over 20 MB)"
    summary, topics = read_body(body_text(msg))
    return add(rest, summary, topics, sent_date(msg), name, data)


# ------------------------------------------------------------------ the mailbox

def google_json(url, token=None, data=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded" if isinstance(data, bytes) else "application/json"
        if not isinstance(data, bytes):
            data = json.dumps(data).encode("utf-8")
    with request.urlopen(request.Request(url, data=data, headers=headers), timeout=30) as response:
        return json.load(response)


def gmail_access_token(cfg):
    body = parse.urlencode({
        "client_id": cfg["google_client_id"],
        "client_secret": cfg["google_client_secret"],
        "refresh_token": cfg["google_refresh_token"],
        "grant_type": "refresh_token",
    }).encode("utf-8")
    return google_json("https://oauth2.googleapis.com/token", data=body)["access_token"]


def check_gmail_api(cfg):
    """Read the dedicated Gmail inbox using OAuth and mark processed mail as read."""
    token = gmail_access_token(cfg)
    base = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
    results = []
    ids = []
    page = None
    while True:
        params = {"labelIds": ["INBOX", "UNREAD"], "maxResults": 100}
        if page:
            params["pageToken"] = page
        listing = google_json(base + "?" + parse.urlencode(params, doseq=True), token)
        ids.extend(item["id"] for item in listing.get("messages", []))
        page = listing.get("nextPageToken")
        if not page:
            break
    for message_id in ids:
        ident = parse.quote(message_id, safe="")
        response = google_json(base + "/" + ident + "?format=raw", token)
        raw = base64.urlsafe_b64decode(response["raw"] + "===")
        try:
            result = handle(email.message_from_bytes(raw, policy=email.policy.default), cfg)
        except Exception as e:  # leave it unread so the next run tries again
            print(f"  error on one email ({type(e).__name__}); left unread")
            continue
        google_json(base + "/" + ident + "/modify", token, {"removeLabelIds": ["UNREAD"]})
        results.append(result)
    return results

def check_inbox(cfg):
    results = []
    box = imaplib.IMAP4_SSL(cfg["host"], cfg["port"])
    try:
        box.login(cfg["user"], cfg["password"])
        box.select(cfg["folder"])
        typ, data = box.search(None, "UNSEEN")
        for num in (data[0].split() if data and data[0] else []):
            typ, parts = box.fetch(num, "(BODY.PEEK[])")
            raw = next((p[1] for p in parts if isinstance(p, tuple)), None)
            if raw is None:
                continue
            try:
                result = handle(email.message_from_bytes(raw, policy=email.policy.default), cfg)
            except Exception as e:  # leave it unread so the next run tries again
                print(f"  error on one email ({type(e).__name__}); left unread")
                continue
            box.store(num, "+FLAGS", "\\Seen")
            results.append(result)
    finally:
        try:
            box.logout()
        except Exception:
            pass
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--eml", nargs="*", help="process saved .eml files instead of the inbox (for testing)")
    args = ap.parse_args()
    cfg = settings()
    if args.eml:
        if not cfg["code"] or not cfg["allowed"]:
            sys.exit("Set JOURNAL_CODE and JOURNAL_ALLOWED_SENDERS first.")
        results = [handle(email.message_from_bytes(Path(f).read_bytes(), policy=email.policy.default), cfg) for f in args.eml]
    else:
        oauth_keys = (("JOURNAL_GOOGLE_CLIENT_ID", cfg["google_client_id"]),
                      ("JOURNAL_GOOGLE_CLIENT_SECRET", cfg["google_client_secret"]),
                      ("JOURNAL_GOOGLE_REFRESH_TOKEN", cfg["google_refresh_token"]))
        oauth_requested = any(v for _, v in oauth_keys)
        auth_keys = oauth_keys if oauth_requested else (("JOURNAL_IMAP_USER", cfg["user"]),
                                                        ("JOURNAL_IMAP_PASSWORD", cfg["password"]))
        missing = [k for k, v in (*auth_keys, ("JOURNAL_CODE", cfg["code"]),
                                  ("JOURNAL_ALLOWED_SENDERS", cfg["allowed"])) if not v]
        if missing:
            if oauth_requested:
                sys.exit("Journal Google sign-in setup incomplete. Missing " + ", ".join(missing) + ".")
            # Legacy IMAP is not set up yet; don't block regular site deploys.
            print("Journal inbox not set up yet, skipping. Missing " + ", ".join(missing) + ".")
            results = []
        else:
            results = check_gmail_api(cfg) if oauth_requested else check_inbox(cfg)
    for action, detail in results:
        print(f"{action}: {detail}")
    changed = any(a in ("added", "removed") for a, _ in results)
    print(f"{len(results)} email(s) checked, {'changes' if changed else 'no changes'} to publish")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"changed={'true' if changed else 'false'}\n")


if __name__ == "__main__":
    main()
