"""
fetch_papers.py — download every document in data/papers.csv into library/.

Usage:
    python scripts/fetch_papers.py            # fetch everything not yet fetched
    python scripts/fetch_papers.py --retry    # also retry rows whose fetch_status is 'failed'
    python scripts/fetch_papers.py --only D_METR_TH D_ARC_AGI3   # (re)fetch just these, whatever their status
    python scripts/fetch_papers.py --retext D_UN_PANEL_PRELIM    # rewrite library/<ID>.txt from the archived PDF, no download

Some sites refuse automated clients (ACM, OpenReview, a few institute sites). For those, download the file in
a browser, save it as library/<ID>.pdf, and re-run with --retry: the file is adopted and its text extracted.

For each row:
  - downloads the URL (PDF or HTML) to library/<id>.<ext>
  - saves a plain-text extraction to library/<id>.txt (HTML: tags stripped; PDF: pdftotext or PyMuPDF,
    with a "[[page N]]" marker before each page so findings can cite page numbers)
  - writes local_path, fetch_status (ok | failed | skipped), fetched_at back into papers.csv
  - appends a line to data/fetch_log.csv

Books and pages with no downloadable text (publisher pages) are marked 'skipped-book' or recorded as HTML.
arXiv PDF links are normalized to the /pdf/ form.
"""
import csv, json, os, re, shutil, subprocess, sys, time, html
from datetime import datetime, timezone

try:
    import requests
except ImportError:
    sys.exit("pip install requests")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
LIB = os.path.join(ROOT, "library")
os.makedirs(LIB, exist_ok=True)
PAPERS = os.path.join(DATA, "papers.csv")
LOG = os.path.join(DATA, "fetch_log.csv")

# Generic client string on purpose: no project or personal identifiers go out in request headers.
UA = {"User-Agent": "Mozilla/5.0 (compatible; research-archiver/1.0)", "Accept": "application/pdf,text/html;q=0.9,*/*;q=0.8"}
TIMEOUT = 60
MIN_WORDS = 150   # below this an HTML response is a stub, not the document (short statements run to about 180 words)


def n_words(txt: str) -> int:
    """words of text; Chinese, Japanese and Korean have no spaces, so two of their characters count as one word."""
    cjk = len(re.findall(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]", txt))
    return len(txt.split()) + cjk // 2

BOOK_MARKERS = ("penguinrandomhouse.com", "yalebooks", "thecon.ai", "aisnakeoil.com", "hachettebookgroup.com", "press.princeton.edu",
                "mitpress.mit.edu", "harpercollins.com", "simonandschuster.com", "macmillan.com", "wwnorton.com", "global.oup.com")


def embedded_transcript(page: str) -> str:
    """Text of a talk transcript that a page carries as data, not as markup (a `__NEXT_DATA__` block with paragraphs of cues)."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        return ""
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return ""
    paras = []

    def walk(o):
        if isinstance(o, dict):
            cues = o.get("cues")
            if isinstance(cues, list) and cues and all(isinstance(c, dict) and isinstance(c.get("text"), str) for c in cues):
                paras.append(" ".join(c["text"].replace("\n", " ") for c in cues))
            else:
                for v in o.values():
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(data)
    return "\n\n".join(paras)


def strip_html(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|nav|footer|header).*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", raw)).strip()


# pdftotext interleaves the lines of side-by-side columns or boxes in these PDFs, so a sentence cannot be found
# in the text; PyMuPDF reads them in order. Add an ID here, then run --retext <ID> and build_findings.py.
PYMUPDF_FIRST = {"D_UN_PANEL_PRELIM", "D_UN_BRIEF_AGENTS", "D_YALE_AI_LABOR", "D_MANAGING_RISKS"}


# Word's Calibri ligature glyphs carry no usable character mapping in these PDFs: every extractor returns U+FFFD for
# "ti", "ft", "tf", "tti" and a single "t" for "tt". For these IDs the text is rebuilt from the glyph ids. The ids are
# Calibri's; check a new PDF with page.get_texttrace() before adding its ID.
GLYPH_FIX = {"D_RUSSELL_SENATE"}
CALIBRI_LIGATURES = {415: "ti", 425: "tt", 332: "ft", 414: "tf", 427: "tti"}


BIDI_MARKS = re.compile("[\u202a-\u202e\u2066-\u2069]")

# Some pages of these PDFs are scanned images with no text layer. They are read with tesseract (which must be
# installed) and marked "[OCR]" in the text. OCR is less exact than a text layer: a quote from such a page is checked
# against the OCR output. The one repair made is tesseract's habitual "Al" for "AI".
OCR_SCANS = {"D_SSCI_AI_HEARING"}


def ocr_pages(pdf_path: str, pages: list) -> list:
    """Replace the text of pages that have almost none (under 40 words) with OCR of the rendered page."""
    if not shutil.which("tesseract"):
        print("  tesseract not installed: scanned pages left without text"); return pages
    import fitz, tempfile
    with fitz.open(pdf_path) as doc, tempfile.TemporaryDirectory() as tmp:
        if len(doc) != len(pages): return pages
        for i, text in enumerate(pages):
            if len(text.split()) >= 40: continue
            png = os.path.join(tmp, "page.png"); doc[i].get_pixmap(dpi=300).save(png)
            out = subprocess.run(["tesseract", png, "stdout", "-l", "eng"], capture_output=True, timeout=300)
            if out.returncode == 0:
                pages[i] = "[OCR]\n" + re.sub(r"\bAl\b", "AI", out.stdout.decode("utf-8", errors="replace"))
    return pages


def glyph_text(page) -> str:
    """Text of one page from its glyphs, reading order as in the file (single-column documents)."""
    out, base, last_x1 = [], None, None
    for span in page.get_texttrace():
        calibri, chars, size = span["font"].startswith("Calibri"), span["chars"], span["size"]
        for i, (ucs, gid, origin, bbox) in enumerate(chars):
            x, y = origin
            if base is None or abs(y - base) > 0.6 * size:          # a new line (superscripts stay on their line)
                if base is not None: out.append("\n")
                base = y
            elif last_x1 is not None and x - last_x1 > 0.25 * size and out and not out[-1].endswith(" "):
                out.append(" ")
            synthetic_next = i + 1 < len(chars) and chars[i + 1][1] == -1   # the extractor already expanded the ligature
            if calibri and gid in CALIBRI_LIGATURES and not synthetic_next and (ucs == 0xFFFD or (gid == 425 and ucs == 0x74)):
                out.append(CALIBRI_LIGATURES[gid])
            else:
                out.append(chr(ucs))
            last_x1 = bbox[2]
    return "".join(out)


def pdf_to_text(pdf_path: str) -> str:
    """Plain text of a PDF with a [[page N]] marker before each page. Empty string if no extractor works."""
    pages = []
    doc_id = os.path.splitext(os.path.basename(pdf_path))[0]
    if doc_id in GLYPH_FIX:
        try:
            import fitz  # PyMuPDF
            with fitz.open(pdf_path) as doc:
                pages = [glyph_text(pg) for pg in doc]
        except Exception:
            pages = []
    if not any(p.strip() for p in pages) and shutil.which("pdftotext") and doc_id not in PYMUPDF_FIRST:
        try:
            out = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf_path, "-"], capture_output=True, timeout=300)
            if out.returncode == 0:
                pages = out.stdout.decode("utf-8", errors="replace").split("\f")
        except Exception:
            pages = []
    if not any(p.strip() for p in pages):
        try:
            import fitz  # PyMuPDF
            with fitz.open(pdf_path) as doc:
                pages = [pg.get_text() for pg in doc]
        except Exception:
            return ""
    while pages and not pages[-1].strip():
        pages.pop()
    pages = [BIDI_MARKS.sub("", p) for p in pages]       # invisible direction marks that some exports wrap around every line
    if doc_id in OCR_SCANS: pages = ocr_pages(pdf_path, pages)
    return "\n".join(f"[[page {i}]]\n{p.strip()}\n" for i, p in enumerate(pages, 1))


def normalize(url: str) -> str:
    m = re.match(r"https?://arxiv\.org/abs/([^?#]+)", url)
    return f"https://arxiv.org/pdf/{m.group(1)}" if m else url


def fetch_one(row: dict) -> tuple:
    """returns (status, local_path, message)"""
    url = normalize(row["url"].strip())
    if not url:
        return "skipped-nourl", "", "no url"
    if any(m in url for m in BOOK_MARKERS) or row.get("title", "").rstrip().endswith("(book)"):
        return "skipped-book", "", "book / publisher page; no full text to archive"
    # A file saved by hand (for sites that refuse automated clients) is adopted instead of re-downloaded.
    for ext in ("pdf", "html"):
        manual = os.path.join(LIB, f"{row['id']}.{ext}")
        if os.path.exists(manual) and row.get("fetch_status", "") != "ok":
            if ext == "pdf":
                txt = pdf_to_text(manual)
            else:
                with open(manual, encoding="utf-8", errors="replace") as f:
                    txt = strip_html(f.read())
            if n_words(txt) >= MIN_WORDS:
                with open(os.path.join(LIB, f"{row['id']}.txt"), "w", encoding="utf-8") as f:
                    f.write(txt)
                return "ok", os.path.relpath(manual, ROOT), f"adopted file already in library/, {n_words(txt)} words of text"
    try:
        r = requests.get(url, headers=UA, timeout=TIMEOUT, allow_redirects=True)
        code, content, ctype, enc = r.status_code, r.content, r.headers.get("content-type", "").lower(), r.encoding
    except requests.exceptions.SSLError as e:
        # this Python's TLS library is older than the server accepts; curl speaks current TLS. Same request, same client name.
        got = curl_get(url)
        if got is None:
            return "failed", "", f"{type(e).__name__} (and no curl to fall back on)"
        code, content, ctype, enc = got
    except Exception as e:
        return "failed", "", f"{type(e).__name__}: {e}"
    if code != 200:
        return "failed", "", f"HTTP {code}"
    is_pdf = "pdf" in ctype or content[:5] == b"%PDF-"
    if not is_pdf and re.search(r"\.pdf($|[?#])", url, re.I):
        return "failed", "", f"asked for a PDF and got a web page (landing or login page); save the file by hand as library/{row['id']}.pdf and re-run"
    ext = "pdf" if is_pdf else "html"
    path = os.path.join(LIB, f"{row['id']}.{ext}")
    if not is_pdf:
        try:                                   # most pages are UTF-8 whatever the header says; a missing charset must not garble them
            page = content.decode("utf-8")
        except UnicodeDecodeError:
            page = content.decode(enc or "latin-1", errors="replace")
        txt = strip_html(page)
        if n_words(txt) < MIN_WORDS:
            txt = embedded_transcript(page)    # the server sent the whole talk, as data inside the page
        if n_words(txt) < MIN_WORDS:
            # a browser check, a paywall stub or a JS-only page: not an archive copy, so do not keep it
            return "failed", "", f"HTTP 200 but only {n_words(txt)} words of text (browser check / JS-only page); save the file by hand as library/{row['id']}.pdf and re-run"
    with open(path, "wb") as f:
        f.write(content)
    if is_pdf:
        txt = pdf_to_text(path)
    with open(os.path.join(LIB, f"{row['id']}.txt"), "w", encoding="utf-8") as f:
        f.write(txt)
    words = n_words(txt)
    note = "" if words >= MIN_WORDS else "  WARNING: no text layer (scanned PDF?)"
    return "ok", os.path.relpath(path, ROOT), f"{len(content)} bytes, {ctype.split(';')[0]}, {words} words of text{note}"


def curl_get(url: str):
    """(status, body, content-type, None) through the system curl, or None if curl is missing or fails."""
    if not shutil.which("curl"):
        return None
    try:
        out = subprocess.run(["curl", "-sS", "-L", "--max-time", str(TIMEOUT), "-A", UA["User-Agent"], "-H", "Accept: " + UA["Accept"],
                              "-w", "\n%{http_code} %{content_type}", "--", url], capture_output=True, timeout=TIMEOUT + 10)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    body, _, tail = out.stdout.rpartition(b"\n")
    parts = tail.decode("ascii", errors="replace").split(" ", 1)
    return int(parts[0]) if parts[0].isdigit() else 0, body, (parts[1] if len(parts) > 1 else "").lower(), None


def main():
    args = sys.argv[1:]
    retry = "--retry" in args
    only = set()
    if "--only" in args:
        only = set(args[args.index("--only") + 1:])

    if "--retext" in args:
        for did in args[args.index("--retext") + 1:]:
            pdf = os.path.join(LIB, did + ".pdf")
            txt = pdf_to_text(pdf) if os.path.exists(pdf) else ""
            if n_words(txt) < MIN_WORDS:
                print(f"{did}: no PDF in library/ or no text in it; left as it was"); continue
            with open(os.path.join(LIB, did + ".txt"), "w", encoding="utf-8") as f:
                f.write(txt)
            print(f"{did}: text rewritten, {n_words(txt)} words")
        return

    with open(PAPERS, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        fields = list(rows[0].keys())

    new_log = not os.path.exists(LOG)
    logf = open(LOG, "a", newline="", encoding="utf-8")
    log = csv.writer(logf)
    if new_log:
        log.writerow(["timestamp", "id", "url", "status", "local_path", "message"])

    n_ok = n_fail = n_skip = 0
    for row in rows:
        if only and row["id"] not in only:
            continue
        st = row.get("fetch_status", "")
        if not only and (st == "ok" or (st.startswith("skipped") and not retry) or (st == "failed" and not retry)):
            continue   # --only always re-fetches the rows it names
        status, path, msg = fetch_one(row)
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        row["fetch_status"], row["local_path"], row["fetched_at"] = status, path, ts
        log.writerow([ts, row["id"], row["url"], status, path, msg])
        print(f"{status:14s} {row['id']:22s} {msg}")
        n_ok += status == "ok"; n_fail += status == "failed"; n_skip += status.startswith("skipped")
        time.sleep(1.0)  # be polite to arXiv and small sites
    logf.close()

    with open(PAPERS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
    print(f"\ndone: {n_ok} ok, {n_fail} failed, {n_skip} skipped. See data/fetch_log.csv")


if __name__ == "__main__":
    main()
