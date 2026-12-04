"""
build_manifest.py — write data/library_manifest.csv, one row per document in data/papers.csv.

The downloaded documents in library/ are not distributed with the tables. The manifest says which file each
quote was checked against: where it came from, when it was fetched, how it got here, and the SHA-256 of the
archived file and of its extracted text. Someone who rebuilds the archive with fetch_papers.py can compare
hashes to see whether a page has changed since.

Usage:
    python scripts/build_manifest.py

Columns:
  id, url         the document and the address it was fetched from
  fetch_status    ok | skipped-book | failed (from papers.csv)
  fetched_at      UTC time of the fetch
  obtained        fetched (by fetch_papers.py) | by hand (saved from a browser, see README) | blank if there is no file
  file, bytes, sha256            the archived file in library/
  text_words, text_sha256        its extracted text, library/<ID>.txt

Reads papers.csv, fetch_log.csv and library/. Writes only the manifest.
"""
import csv, hashlib, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_papers import n_words
from build_findings import NO_ARCHIVE, archive_present

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
LIB = os.path.join(ROOT, "library")
OUT = os.path.join(DATA, "library_manifest.csv")
FIELDS = ["id", "url", "fetch_status", "fetched_at", "obtained", "file", "bytes", "sha256", "text_words", "text_sha256"]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def by_hand_ids() -> set:
    """IDs whose last successful log line says the file was already in library/ (saved by a person)."""
    last = {}
    with open(os.path.join(DATA, "fetch_log.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] == "ok":
                last[r["id"]] = r["message"]
    return {i for i, m in last.items() if m.startswith("adopted")}


def main():
    if not archive_present():
        print(NO_ARCHIVE + "\nManifest left as it is.")
        return 1
    hand = by_hand_ids()
    rows, missing = [], []
    with open(os.path.join(DATA, "papers.csv"), encoding="utf-8", newline="") as f:
        for p in csv.DictReader(f):
            row = {k: "" for k in FIELDS}
            row.update(id=p["id"], url=p["url"], fetch_status=p["fetch_status"], fetched_at=p["fetched_at"])
            path = os.path.join(ROOT, p["local_path"]) if p["local_path"] else ""
            if path and os.path.isfile(path):
                row.update(obtained="by hand" if p["id"] in hand else "fetched", file=os.path.basename(path),
                           bytes=os.path.getsize(path), sha256=sha256(path))
                txt = os.path.join(LIB, p["id"] + ".txt")
                if os.path.isfile(txt):
                    with open(txt, encoding="utf-8", errors="replace") as t:
                        row.update(text_words=n_words(t.read()), text_sha256=sha256(txt))
                else:
                    missing.append(f"{p['id']}: no extracted text")
            elif p["fetch_status"] == "ok":
                missing.append(f"{p['id']}: papers.csv says ok but {p['local_path'] or 'no file'} is not there")
            rows.append(row)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    have = [r for r in rows if r["file"]]
    print(f"{os.path.relpath(OUT, ROOT)}: {len(rows)} documents, {len(have)} with an archived file "
          f"({sum(r['obtained'] == 'by hand' for r in have)} by hand), {sum(int(r['bytes']) for r in have) / 1e6:.0f} MB")
    for m in missing:
        print("MISSING", m)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
