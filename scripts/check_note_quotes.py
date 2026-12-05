#!/usr/bin/env python3
"""Check that every phrase quoted inside a position note is in an archived document.

A note may quote (in '...' or "...") the documents its row cites, including those the independent check keeps
apart from the evidence (partial_doc_ids, dissent_doc_ids). It may also quote, as context, a document
of the same camp that the row does not cite, or a document it names by ID; those are counted separately.
Anything else is reported: a paraphrase in quotation marks, a source that is not archived, or a misquote.
Notes that say their quotations are translated are skipped, since a translation cannot match the source text.

usage: python3 scripts/check_note_quotes.py [--context]      --context also lists the context quotations
exit status 1 if a phrase is not found.
"""
import csv, difflib, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_findings import Text, LIB, NO_ARCHIVE, archive_present  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_LEN = 12                                   # shorter phrases are too common to be worth checking


def norm(s):
    return re.sub(r"[^a-z0-9　-鿿]+", " ", unicodedata.normalize("NFKC", s).lower()).strip()


_flat, _text = {}, {}
def flat(doc):
    if doc not in _flat:
        p = os.path.join(LIB, doc + ".txt")
        _flat[doc] = norm(open(p, encoding="utf-8", errors="replace").read()) if os.path.exists(p) else ""
    return _flat[doc]


def has(doc, phrase):
    """the phrase is in the document: ignoring case and punctuation, or by the quote matcher's layout rules"""
    if norm(phrase) in flat(doc):
        return True
    if doc not in _text:
        _text[doc] = Text(doc)
    t = _text[doc]
    return t.ok and (t.find(phrase)[0] or t.find(phrase[:1].upper() + phrase[1:])[0])


def phrases(note):
    return re.findall(r"(?<![A-Za-z])'([^']{%d,}?)'(?![A-Za-z])" % MIN_LEN, note) + re.findall(r'"([^"]{%d,}?)"' % MIN_LEN, note)


def parts(q):
    """'a ... b' and 'a [x] b' are checked piece by piece"""
    return [x.strip() for x in re.split(r"\s*(?:\.\.\.|…|\[[^\]]*\])\s*", q) if len(x.strip()) >= 10] or [q]


def closest(q, docs):
    best = (0.0, "", "")
    nq = norm(q); anchor = max(nq.split(), key=len)
    for d in docs:
        t = flat(d)
        for m in re.finditer(re.escape(anchor), t):
            win = t[max(0, m.start() - len(nq)):m.end() + len(nq)]
            r = sum(b.size for b in difflib.SequenceMatcher(None, nq, win, autojunk=False).get_matching_blocks()) / max(1, len(nq))
            if r > best[0]:
                best = (r, d, win)
    return best


def check():
    if not archive_present():
        sys.exit(NO_ARCHIVE)
    rd = lambda f: list(csv.DictReader(open(os.path.join(ROOT, "data", f), newline="", encoding="utf-8")))
    papers = {r["id"]: r for r in rd("papers.csv")}
    n, context, missing = 0, [], []
    for p in rd("positions.csv"):
        if re.search(r"translat", p["note"], re.I):
            continue
        # the documents the row lists: its evidence, and those the independent check keeps apart from it
        cited = [d for col in ("evidence_doc_ids", "partial_doc_ids", "dissent_doc_ids") for d in (p.get(col) or "").split(";") if d]
        for q in phrases(p["note"]):
            n += 1
            if all(any(has(d, x) for d in cited) for x in parts(q)):
                continue
            others = [d for d, r in papers.items() if d not in cited and (r["camp_id"] == p["camp_id"] or d in p["note"])]
            src = [d for d in others if all(has(d, x) for x in parts(q))]
            (context if src else missing).append((p["claim_id"], p["camp_id"], q, src, cited))
    return n, context, missing


if __name__ == "__main__":
    n, context, missing = check()
    print(f"{n} quoted phrases in position notes: {n - len(context) - len(missing)} in a cited document, "
          f"{len(context)} in a same-camp or named document the row does not cite, {len(missing)} not found")
    if "--context" in sys.argv:
        for k, c, q, src, _ in context:
            print(f"  context  {k} {c}: '{q}'  <- {', '.join(src)}")
    for k, c, q, _, cited in missing:
        r, d, win = closest(q, cited)
        print(f"  NOT FOUND {k} {c}: '{q}'\n      closest ({r:.2f}) in {d or '-'}: {win[:200]}")
    sys.exit(1 if missing else 0)
