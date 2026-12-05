"""
consistency.py — list where the map disagrees with itself. Reads data/positions.csv and
data/position_checks.csv, writes data/consistency.csv. Resolves nothing.

A position check is one document read against one row (claim x camp); build_findings.py compiles the checks
from the extracts. The stance a check records can differ from the stance its row has now, because rows were
revised after the documents were read. This script lists those differences:

  row_changed         a check whose stance differs from the stance its row has now
  row_missing         a check whose claim and camp have no row
  doc_stance_differs  a row_changed check of kind `additional` (the document's own stance on the claim);
                      detail says whether the document is still in the row's evidence_doc_ids
  lead_quote_partly   a row whose quote document is checked `partly` for that row
  only_doc_partly     a lead_quote_partly row with no other evidence document

Standard library only; the output is sorted, so two runs on the same tables give the same file.

Usage:  python scripts/consistency.py
"""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TYPES = ("row_changed", "row_missing", "doc_stance_differs", "lead_quote_partly", "only_doc_partly")
FIELDS = ["type", "doc_id", "claim_id", "camp_id", "detail"]


def load(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def find(positions=None, checks=None):
    """the rows of consistency.csv, as a list of dicts"""
    positions = load("positions.csv") if positions is None else positions
    checks = load("position_checks.csv") if checks is None else checks
    row = {(p["claim_id"], p["camp_id"]): p for p in positions}
    out = []
    for c in checks:
        p = row.get((c["claim_id"], c["camp_id"]))
        base = dict(doc_id=c["doc_id"], claim_id=c["claim_id"], camp_id=c["camp_id"])
        if p is None:
            out.append(dict(base, type="row_missing", detail=f"{c['kind']} check, {c['stance'] or 'no stance'}, {c['verdict']}"))
            continue
        if c["stance"] and c["stance"] != p["stance"]:
            out.append(dict(base, type="row_changed", detail=f"check says {c['stance']} ({c['kind']}, {c['verdict']}); the row is {p['stance']}"))
            if c["kind"] == "additional":
                listed = c["doc_id"] in p["evidence_doc_ids"].split(";")
                out.append(dict(base, type="doc_stance_differs",
                                detail=f"document read as {c['stance']}; the row is {p['stance']}; "
                                       + ("still listed as evidence" if listed else "not listed as evidence")))
        if c["verdict"] == "partly" and c["doc_id"] == p["quote_doc"]:
            out.append(dict(base, type="lead_quote_partly", detail=f"the row's quote document states its stance ({p['stance']}) only partly"))
            if [d for d in p["evidence_doc_ids"].split(";") if d] == [c["doc_id"]]:
                out.append(dict(base, type="only_doc_partly", detail="and it is the row's only evidence document"))
    return sorted(out, key=lambda r: (TYPES.index(r["type"]), r["claim_id"], r["camp_id"], r["doc_id"]))


def counts(rows):
    return {t: sum(r["type"] == t for r in rows) for t in TYPES}


if __name__ == "__main__":
    rows = find()
    with open(os.path.join(DATA, "consistency.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    n = counts(rows)
    still = sum(r["type"] == "doc_stance_differs" and "still listed" in r["detail"] for r in rows)
    print(f"wrote consistency.csv: {len(rows)} rows; " + ", ".join(f"{t} {n[t]}" for t in TYPES)
          + f" ({still} of the doc_stance_differs documents are still listed as evidence)")
