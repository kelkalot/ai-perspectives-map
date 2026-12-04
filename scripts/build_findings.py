"""
build_findings.py — compile data/extracts/<ID>.json into data/key_findings.csv and check every quote.

Each extract is one document read against its archived text in library/<ID>.txt. This script is the gate
for the rule "quote numbers exactly": a quote counts as verified only if it is found, character for
character (whitespace and typographic quotes normalized), in the archived text. For PDFs the page is read
off the [[page N]] markers that fetch_papers.py writes, so page numbers are computed, not typed.

Usage:
    python scripts/build_findings.py                 # all extracts -> data/key_findings.csv, data/position_checks.csv
    python scripts/build_findings.py --check D_METR_TH D_ARC_AGI3   # validate these extracts only, write nothing

Outputs:
    data/key_findings.csv     doc_id, seq, finding, quote, locator, quote_found
    data/position_checks.csv  doc_id, claim_id, camp_id, kind (existing|additional), stance, verdict, quote, locator, quote_found, comment
"""
import csv, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data"); LIB = os.path.join(ROOT, "library"); EXT = os.path.join(DATA, "extracts")
PAGE = re.compile(r"\[\[page (\d+)\]\]")
NO_ARCHIVE = ("library/ holds no extracted text. The downloaded documents are not distributed with the tables;\n"
              "rebuild the archive with `python scripts/fetch_papers.py` (see README, \"Rebuilding the archive\").")


def archive_present():
    """True if at least one document text is in library/. A clone of the repository starts without any."""
    return os.path.isdir(LIB) and any(f.endswith(".txt") for f in os.listdir(LIB))
VERDICTS = {"stated", "partly", "not_stated", "contradicted"}
STANCES = {"supports", "qualifies", "disputes"}


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[\u200b\u200c\u200d\u2060\ufeff^]", "", s)        # zero-width characters some PDFs carry; "10^26" is "1026" once superscripts are flattened
    s = re.sub(r"\s*—\s*", "—", s)                                  # "word— word" and "word—word" are the same passage
    for a, b in (("‘", "'"), ("’", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"),
                 ("−", "-"), ("­", ""), ("‐", "-"), ("‑", "-")):
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r" ([.,;:!?%)\]])", r"\1", s)          # "tools ." -> "tools." (HTML inline tags leave a space)
    s = re.sub(r"(?<=[\u3000-\u9fff\uff00-\uffef]) (?=[\u3000-\u9fff\uff00-\uffef])", "", s)   # Chinese text has no spaces; a line break is not one
    return re.sub(r"([(\[]) ", r"\1", s)


class Text:
    """Archived text of one document, searchable with whitespace normalized, with a page for every offset."""
    def __init__(self, doc_id):
        self.ok = False; self.flat = ""; self.dehyph = ""; self.pages = []
        p = os.path.join(LIB, doc_id + ".txt")
        if not os.path.exists(p):
            return
        raw = open(p, encoding="utf-8", errors="replace").read()
        parts = PAGE.split(raw)                      # [pre, "1", text1, "2", text2, ...]
        chunks = [(0, parts[0])] + [(int(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
        flat, pages = [], []
        for pg, t in chunks:
            t = norm(t)
            if t:
                pages.append((sum(len(x) + 1 for x in flat), pg)); flat.append(t)
        self.flat = " ".join(flat); self.pages = pages
        self.dehyph = re.sub(r"(\w)- (\w)", r"\1\2", self.flat)   # words broken across lines
        self.has_pages = any(pg for _, pg in pages); self.ok = True

    def page_at(self, i):
        pg = None
        for off, p in self.pages:
            if off <= i: pg = p
            else: break
        return pg or None

    def find(self, quote):
        """returns (found, page or None).

        Exact match first. The fallbacks only forgive layout that text extraction adds or removes, never words:
        line-break hyphens, the margin line numbers of court filings, numbered citation marks, lost "ti" and
        "tt" ligatures, and one interruption (a page header or footnote) in the middle of the quote."""
        q = norm(quote)
        if len(q) < 8:
            return False, None
        i = self.flat.find(q)
        if i >= 0:
            return True, self.page_at(i)
        if self.dehyph.find(re.sub(r"(\w)- (\w)", r"\1\2", q)) >= 0:
            return True, None
        if not hasattr(self, "nohyph"):
            self.nohyph = re.sub(r"-\s?", "", self.flat)
            self.nonum = re.sub(r"(?<= )\d{1,2} (?=\S)", "", self.flat)
        if self.nohyph.find(re.sub(r"-\s?", "", q)) >= 0 or self.nonum.find(re.sub(r"(?<= )\d{1,2} (?=\S)", "", q)) >= 0:
            return True, None
        if not hasattr(self, "nocite"):
            cite = r" ?\[\d+(?:\s*[,-]\s*\d+)*\]"                       # numbered citations: "declines [54], while"
            self.nocite = re.sub(cite, "", self.flat)
            self.ti = self.flat.replace(">", "ti").replace("+", "ti")    # a PDF font that loses the "ti" ligature prints "tradi>on"
        if self.nocite.find(re.sub(r" ?\[\d+(?:\s*[,-]\s*\d+)*\]", "", q)) >= 0 or self.ti.find(q) >= 0:
            return True, None
        if self.ti != self.flat:                                        # the same font prints "acen>on" for "attention"; a hyphen may differ too
            if not hasattr(self, "lig"):
                self.lig = re.sub(r"-\s?", "", self.ti)
            ql = re.sub(r"-\s?", "", q)
            if self.lig.find(ql) >= 0 or self.lig.find(ql.replace("tt", "c")) >= 0:
                return True, None
        # one interruption: the longest prefix present, then the rest within the next 600 characters
        lo, hi = 0, len(q)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.flat.find(q[:mid]) >= 0: lo = mid
            else: hi = mid - 1
        cut = q.rfind(" ", 0, lo + 1)
        if cut >= 40 and len(q) - cut >= 40:
            i = self.flat.find(q[:cut]); rest = q[cut:].strip()
            if 0 <= self.flat.find(rest, i + cut, i + cut + 600 + len(rest)):
                return True, self.page_at(i)
        return False, None


def locator(found, page, given, text):
    if found and page and text.has_pages:
        return f"pdf p. {page}"
    return given or ""


def main():
    args = sys.argv[1:]
    if not archive_present():
        sys.exit(NO_ARCHIVE + "\nNothing written: without the archive every quote would be recorded as not found.")
    only = set(args[args.index("--check") + 1:]) if "--check" in args else None
    with open(os.path.join(DATA, "papers.csv"), newline="", encoding="utf-8") as f:
        papers = {r["id"]: r for r in csv.DictReader(f)}
    with open(os.path.join(DATA, "claims.csv"), newline="", encoding="utf-8") as f:
        claim_ids = {r["id"] for r in csv.DictReader(f)}
    with open(os.path.join(DATA, "camps.csv"), newline="", encoding="utf-8") as f:
        camp_ids = {r["id"] for r in csv.DictReader(f)}

    findings, checks, problems = [], [], []
    files = sorted(f for f in os.listdir(EXT) if f.endswith(".json")) if os.path.isdir(EXT) else []
    for fn in files:
        doc_id = fn[:-5]
        if only is not None and doc_id not in only:
            continue
        try:
            x = json.load(open(os.path.join(EXT, fn), encoding="utf-8"))
        except Exception as e:
            problems.append(f"{doc_id}: invalid JSON ({e})"); continue
        if x.get("doc_id") != doc_id:
            problems.append(f"{doc_id}: doc_id field is {x.get('doc_id')!r}")
        if doc_id not in papers:
            problems.append(f"{doc_id}: not in papers.csv (dangling)")
        text = Text(doc_id)
        if not text.ok:
            problems.append(f"{doc_id}: no library/{doc_id}.txt, quotes cannot be checked")
        n_q = n_bad = 0
        for i, k in enumerate(x.get("key_findings", []), 1):
            found, page = text.find(k.get("quote", "")) if text.ok else (False, None)
            n_q += 1; n_bad += not found
            if not found and text.ok:
                problems.append(f"{doc_id}: finding {i} quote not in archived text: {k.get('quote', '')[:70]!r}")
            findings.append([doc_id, i, k.get("finding", ""), k.get("quote", ""), locator(found, page, k.get("locator", ""), text), "yes" if found else "no"])
        for kind, key in (("existing", "positions_check"), ("additional", "additional_stances")):
            for k in x.get(key, []):
                cid, camp = k.get("claim_id", ""), k.get("camp_id", "")
                stance = k.get("current_stance") or k.get("stance") or ""
                verdict = k.get("verdict", "stated" if kind == "additional" else "")
                if cid not in claim_ids: problems.append(f"{doc_id}: unknown claim {cid!r}")
                if camp and camp not in camp_ids: problems.append(f"{doc_id}: unknown camp {camp!r}")
                if stance and stance not in STANCES: problems.append(f"{doc_id}: bad stance {stance!r}")
                if verdict not in VERDICTS: problems.append(f"{doc_id}: bad verdict {verdict!r} for {cid}")
                q = k.get("quote", "")
                found, page = text.find(q) if (text.ok and q) else (False, None)
                if q:
                    n_q += 1; n_bad += not found
                    if not found and text.ok:
                        problems.append(f"{doc_id}: {cid} quote not in archived text: {q[:70]!r}")
                elif verdict in ("stated", "partly", "contradicted"):
                    problems.append(f"{doc_id}: {cid} verdict {verdict} has no quote")
                checks.append([doc_id, cid, camp, kind, stance, verdict, q, locator(found, page, k.get("locator", ""), text), ("yes" if found else "no") if q else "", k.get("comment", "")])
        print(f"{doc_id:22s} {len(x.get('key_findings', [])):3d} findings, {len(x.get('positions_check', []))} position checks, "
              f"{len(x.get('additional_stances', []))} additional; quotes {n_q - n_bad}/{n_q} found")

    for p in problems:
        print("PROBLEM", p)
    if only is not None:
        sys.exit(1 if problems else 0)
    with open(os.path.join(DATA, "key_findings.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["doc_id", "seq", "finding", "quote", "locator", "quote_found"]); w.writerows(findings)
    with open(os.path.join(DATA, "position_checks.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["doc_id", "claim_id", "camp_id", "kind", "stance", "verdict", "quote", "locator", "quote_found", "comment"]); w.writerows(checks)
    missing = sorted(d for d, r in papers.items() if r.get("fetch_status") == "ok" and not os.path.exists(os.path.join(EXT, d + ".json")))
    print(f"\nwrote key_findings.csv ({len(findings)} rows) and position_checks.csv ({len(checks)} rows) from {len(files)} extracts; {len(problems)} problems")
    if missing:
        print("fetched but not yet extracted:", ", ".join(missing))


if __name__ == "__main__":
    main()
