"""
validate.py — check every table against the conventions in CLAUDE.md. Reads only; exits 1 on any error.

Errors (must fix):
  - an ID in core.csv that is duplicated, has the wrong prefix for its type, or is missing from its detail table
  - a detail-table row or an edge that references an ID not in core.csv (dangling reference)
  - a camp_id, org_id or current_org_id that does not exist
  - an edge relation that is not in RELATIONS below (the same list as in README, "Relations in edges.csv")
  - a person with more than one `current` stint (a second simultaneous role is `concurrent`), or whose
    people.current_org_id disagrees with careers.csv
  - a position without an evidence document, or citing a document that is not in papers.csv
  - a `verified` row with no evidence_url (orgs, people, careers, edges other than stance edges)
  - an e-mail address anywhere in a table or an extract (the data holds no personal contact details)
  - a `verified` position whose quote is not in the archived text (skipped, with a notice, when library/ holds
    no extracted text at all: the documents are not distributed with the tables)

Warnings (worth a look):
  - evidence_url on a domain that is not a primary source (aggregators, mirrors)
  - documents fetched but not yet extracted; documents that could not be fetched
  - camps with no positions; claims with fewer than two positions
  - the number of places where a document check and its row disagree, by type (consistency.py lists them)

Usage:  python scripts/validate.py
"""
import csv, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_findings import Text, archive_present
import consistency

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RELATIONS = set("""funds provides_access provides_infrastructure supplies_data partners_with spun_out co_authored
investigated_with part_of sits_on_panel chairs secretariat reviewed builds_on rebuts attacks amplifies lineage led_to
benchmark_adopted_by reports_on same_event hosts works_at formerly_at published supports qualifies disputes evidences""".split())
PREFIX = {"camp": "C", "org": "O_", "person": "P_", "document": "D_", "claim": "K"}
WEAK_SOURCES = ("digg.com", "greaterwrong.com", "allpcb.com", "magica.com", "neoteo.com", "dealroom.co", "ibtimes.com", "linkedin.com")


def load(n):
    p = os.path.join(DATA, n)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    err, warn = [], []
    core = load("core.csv"); camps = load("camps.csv"); orgs = load("orgs.csv"); people = load("people.csv")
    papers = load("papers.csv"); claims = load("claims.csv"); positions = load("positions.csv")
    careers = load("careers.csv"); edges = load("edges.csv")
    ids = {}
    for r in core:
        if r["id"] in ids: err.append(f"core: duplicate id {r['id']}")
        ids[r["id"]] = r
        if not r["id"].startswith(PREFIX.get(r["type"], "?")) or not re.fullmatch(r"[A-Z0-9_]+", r["id"]):
            err.append(f"core: id {r['id']} does not fit type {r['type']}")
        if r["confidence"] not in ("verified", "memory"): err.append(f"core: {r['id']} confidence {r['confidence']!r}")
    camp_ids = {c["id"] for c in camps}
    for name, rows, typ in (("camps", camps, "camp"), ("orgs", orgs, "org"), ("people", people, "person"), ("papers", papers, "document"), ("claims", claims, "claim")):
        seen = set()
        for r in rows:
            if r["id"] in seen: err.append(f"{name}: duplicate id {r['id']}")
            seen.add(r["id"])
            if r["id"] not in ids: err.append(f"{name}: {r['id']} is not in core.csv")
            elif ids[r["id"]]["type"] != typ: err.append(f"{name}: {r['id']} has type {ids[r['id']]['type']} in core.csv")
            if r.get("camp_id") and r["camp_id"] not in camp_ids: err.append(f"{name}: {r['id']} camp_id {r['camp_id']} does not exist")
        for i in ids.values():
            if i["type"] == typ and i["id"] not in seen: err.append(f"core: {i['id']} ({typ}) has no row in {name}.csv")
    org_ids = {o["id"] for o in orgs}; person_ids = {p["id"] for p in people}; paper_ids = {p["id"] for p in papers}; claim_ids = {c["id"] for c in claims}
    for r in orgs + people:
        if r["confidence"] == "verified" and not r["evidence_url"]: err.append(f"{r['id']}: verified but no evidence_url")
    for p in people:
        if p["current_org_id"] and p["current_org_id"] not in org_ids: err.append(f"people: {p['id']} current_org_id {p['current_org_id']} does not exist")
    for d in papers:
        if d["org_id"] and d["org_id"] not in org_ids: err.append(f"papers: {d['id']} org_id {d['org_id']} does not exist")
    # careers
    cur = {}
    for c in careers:
        if c["person_id"] not in person_ids: err.append(f"careers: person {c['person_id']} does not exist")
        if c["org_id"] not in org_ids: err.append(f"careers: org {c['org_id']} does not exist ({c['person_id']})")
        if c["kind"] not in ("current", "concurrent", "former"): err.append(f"careers: {c['person_id']} kind {c['kind']!r}")
        if c["kind"] == "current": cur.setdefault(c["person_id"], []).append(c["org_id"])
        if c["confidence"] == "verified" and not c["evidence_url"]: err.append(f"careers: {c['person_id']}>{c['org_id']} verified but no evidence_url")
    for pid, os_ in cur.items():
        if len(os_) > 1: err.append(f"careers: {pid} has {len(os_)} current stints")
    with_career = {c["person_id"] for c in careers}
    for p in people:
        want = cur.get(p["id"], [""])[0] if p["id"] in with_career else p["current_org_id"]
        if p["id"] in with_career and p["current_org_id"] != want:
            err.append(f"people: {p['id']} current_org_id {p['current_org_id']!r} but careers.csv says {want!r}")
    # edges
    for e in edges:
        for k in ("source_id", "target_id"):
            if e[k] not in ids: err.append(f"edges: {e['source_id']} -{e['relation']}-> {e['target_id']}: {e[k]} is not in core.csv")
        if e["relation"] not in RELATIONS: err.append(f"edges: relation {e['relation']!r} is not a known relation, see RELATIONS in validate.py ({e['source_id']} -> {e['target_id']})")
        if e["confidence"] == "verified" and not e["evidence_url"]: err.append(f"edges: {e['source_id']} -{e['relation']}-> {e['target_id']} verified but no evidence_url")
    for name, rows in (("orgs", orgs), ("people", people), ("careers", careers), ("edges", edges)):
        for r in rows:
            u = r.get("evidence_url", "")
            if any(w in u for w in WEAK_SOURCES):
                warn.append(f"{name}: weak source {u} ({r.get('id') or r.get('person_id') or r.get('source_id')})")
            if "wikipedia.org" in u and r.get("confidence") == "verified":
                warn.append(f"{name}: verified on a Wikipedia page, which is a pointer and not the source ({r.get('id') or r.get('person_id') or r.get('source_id')})")
    # positions
    texts, seen = {}, set()
    have_archive = archive_present()
    for p in positions:
        key = (p["claim_id"], p["camp_id"])
        if key in seen: err.append(f"positions: {key} appears twice")
        seen.add(key)
        if p["claim_id"] not in claim_ids: err.append(f"positions: claim {p['claim_id']} does not exist")
        if p["camp_id"] not in camp_ids: err.append(f"positions: camp {p['camp_id']} does not exist")
        docs = [d for d in p["evidence_doc_ids"].split(";") if d]
        if not docs: err.append(f"positions: {key} has no evidence document")
        for d in docs:
            if d not in paper_ids: err.append(f"positions: {key} cites {d}, which is not in papers.csv")
        scope = p.get("scope", "camp")
        if scope not in ("camp", "split", "dissent", "single"): err.append(f"positions: {key} has scope {scope!r}")
        if scope == "split" and p["stance"] != "qualifies": err.append(f"positions: {key} is a split camp recorded as {p['stance']}; a split is recorded as qualifies")
        if p.get("confidence") == "verified" and have_archive:
            t = texts.setdefault(p["quote_doc"], Text(p["quote_doc"]))
            if not (t.ok and t.find(p["quote"])[0]): err.append(f"positions: {key} is verified but its quote is not in library/{p['quote_doc']}.txt")
    email = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
    for name, rows in (("orgs", orgs), ("people", people), ("papers", papers), ("careers", careers), ("edges", edges), ("positions", positions)):
        for r in rows:
            if any("@" in (v or "") and email.search(v) for k, v in r.items() if not k.endswith("url")):
                err.append(f"{name}: e-mail address in the row of {r.get('id') or r.get('person_id') or r.get('source_id') or r.get('claim_id')}")
    ext_dir = os.path.join(DATA, "extracts")
    for fn in sorted(os.listdir(ext_dir)) if os.path.isdir(ext_dir) else []:
        with open(os.path.join(ext_dir, fn), encoding="utf-8") as f:
            body = f.read()
        if "@" in body and email.search(re.sub(r"https?://\S+", "", body)): err.append(f"extracts: e-mail address in {fn}")
    STATUSES = ("agreed", "mostly-agreed", "qualified", "mostly-rejected", "rejected", "leans-for", "leans-against", "contested", "polarized", "narrow", "single-camp")
    for c in claims:
        n = sum(p["claim_id"] == c["id"] for p in positions)
        if n < 2: warn.append(f"claims: {c['id']} has {n} position(s)")
        if c.get("status") not in STATUSES: err.append(f"claims: {c['id']} has status {c.get('status')!r}; re-run seed_claims.py")
    for c in camps:
        if not any(p["camp_id"] == c["id"] for p in positions): warn.append(f"camps: {c['id']} {c['name']} has no positions")
        if not any(o["camp_id"] == c["id"] for o in orgs): warn.append(f"camps: {c['id']} {c['name']} has no organizations")
    # documents
    ext = os.path.join(DATA, "extracts")
    for d in papers:
        st = d.get("fetch_status", "")
        if st == "ok" and have_archive and not os.path.exists(os.path.join(ROOT, d["local_path"])): err.append(f"papers: {d['id']} marked ok but {d['local_path']} is missing")
        if st == "ok" and not os.path.exists(os.path.join(ext, d["id"] + ".json")): warn.append(f"papers: {d['id']} fetched but not extracted")
        if st == "failed": warn.append(f"papers: {d['id']} could not be fetched ({d['url']})")
        if st == "": warn.append(f"papers: {d['id']} not fetched yet")

    # where the map disagrees with itself: counted here, listed in data/consistency.csv, resolved by neither script
    if os.path.exists(os.path.join(DATA, "position_checks.csv")):
        for t, n in consistency.counts(consistency.find(positions)).items():
            if n: warn.append(f"consistency: {n} {t} (see data/consistency.csv)")

    for w in warn: print("warning:", w)
    for e in err: print("ERROR:", e)
    nv = lambda rows: sum(r.get("confidence") == "verified" for r in rows)
    print(f"\n{len(core)} entities: {len(camps)} camps, {len(orgs)} orgs, {len(people)} people, {len(papers)} documents, {len(claims)} claims; "
          f"{len(edges)} edges, {len(careers)} career stints, {len(positions)} positions")
    print(f"verified: orgs {nv(orgs)}/{len(orgs)}, people {nv(people)}/{len(people)}, careers {nv(careers)}/{len(careers)}, "
          f"edges {nv(edges)}/{len(edges)}, positions {nv(positions)}/{len(positions)}")
    if not have_archive:
        print("quotes and archived files not checked: library/ holds no extracted text (rebuild it with fetch_papers.py; README, \"Rebuilding the archive\")")
    print(f"{len(err)} errors, {len(warn)} warnings")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
