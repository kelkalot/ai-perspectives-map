"""
build_explorer.py — the claims x camps matrix as one interactive page.

Reads data/*.csv and the notes in data/extracts/ (read-only). Writes graph/index.html: a single file with
its data, styles and script inside, so it opens from disk, needs no server and loads nothing from the network.

What the page shows:
  matrix    a table, claims in rows and camps in columns; a cell is the camp's stance, with the same colours
            and scope marks as agreement_matrix.png; rows can be filtered by topic, status and text, and the
            text also finds documents by title, author or publishing organization
  a cell    the note, the quote and its source, every document cited for the position with the verdict of
            its check, and the other documents that were read against the same claim for that camp
  the independent check   in each cell, which readers (Claude, the outside models) read a cited document as the
            cell's stance; cells the check changed or added are marked, and a changed cell shows what it was before
  a claim   its status and every camp's position on it
  a camp    its core claim, its positions, its organizations and its documents
  a document  its citation, its key findings with their quotes, and the positions that cite it

People are not listed on this page; the network views (connections.html) show them.

Usage:
    python scripts/build_explorer.py
"""
import csv, json, os, re
from camp_style import (camp_style, tint, INK, INK_SOFT, SURFACE, STANCE_COLOR, STATUS_ORDER, STATUS_GLOSS, SCOPE_MARK,
                        KEEP_QUERY)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data"); OUT = os.path.join(ROOT, "graph")
REPO_URL = "https://github.com/kelkalot/ai-perspectives-map"
CONTACT = "michael@simula.no"       # for corrections and removal requests, as in the README
SCOPE_GLOSS = {"camp": "documents from several members state it, or a statement many of them signed",
               "single": "all evidence comes from one organization or author team",
               "split": "members of the camp disagree; the note says who says what",
               "dissent": "the camp's main line, with a named member who dissents"}
VERDICT_GLOSS = {"stated": "the document states the stance", "partly": "the document states part of it",
                 "not_stated": "the document does not state it", "contradicted": "the document says the opposite"}


def cite():
    """The citation as one line, from CITATION.cff in the repository root."""
    text = open(os.path.join(ROOT, "CITATION.cff"), encoding="utf-8").read()

    def one(key, default=""):
        m = re.search(rf'^\s*(?:- )?{key}:\s*"?([^"\n]+?)"?\s*$', text, re.M)
        return m.group(1) if m else default
    initials = " ".join(w[0] + "." for w in one("given-names").split())
    date, url, doi = one("date-released"), one("url"), one("doi")
    publisher = "Hugging Face. " if "huggingface.co" in url else ""
    link = "https://doi.org/" + doi if doi else url
    return f"{one('family-names')}, {initials} ({date[:4]}). {one('title')}. Snapshot of {date}. {publisher}{link}"


def load(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_opt(name):
    """a table that exists only once the independent check has been applied"""
    return load(name) if os.path.exists(os.path.join(DATA, name)) else []


CHECK_GLOSS = {
    "three_readers": "Claude and both outside models read a cited document as this stance",
    "outside_agree": "both outside models read a cited document as this stance; Claude read it differently or had no reading of it",
    "two_of_three": "Claude and one outside model read a cited document as this stance; the other outside model did not",
    "split_confirmed": "the readers find two different positions in the camp's documents, as the row says",
    "unresolved": "the readers disagree and no rule settles it, or the quote they chose was not found; the row keeps the stance, scope and quote Claude coded",
    "not_checked": "no outside model has read the documents of this row",
}
CHANGE_GLOSS = {
    "relead": "the check replaced the lead quote",
    "scope_changed": "the check recomputed the scope",
    "stance_changed": "the check changed the stance",
    "unsplit": "the check reduced a split row to one stance",
    "added": "the check added this position",
}


def build():
    claims, positions, camps = load("claims.csv"), load("positions.csv"), load("camps.csv")
    papers, orgs, people, core = load("papers.csv"), load("orgs.csv"), load("people.csv"), load("core.csv")
    checks, findings = load("position_checks.csv"), load("key_findings.csv")
    camp_ids = [c["id"] for c in camps]
    pos = {(p["claim_id"], p["camp_id"]): p for p in positions}
    ids = lambda v: [d for d in (v or "").split(";") if d]
    before = {(p["claim_id"], p["camp_id"]): p for p in load_opt("history/positions_before_check.csv")}
    jurors = []
    if os.path.exists(os.path.join(ROOT, "jurors.json")):
        with open(os.path.join(ROOT, "jurors.json"), encoding="utf-8") as f:
            jurors = [{"name": j["name"], "model": j["model"]} for j in json.load(f)["jurors"]]

    def was(p):           # what a row said before the check changed it
        b = before.get((p["claim_id"], p["camp_id"]))
        if not b or p.get("change", "none") in ("none", "added"):
            return None
        return {"s": b["stance"], "scope": b["scope"] or "camp", "q": b["quote"], "qd": b["quote_doc"], "docs": ids(b["evidence_doc_ids"])}
    org_name = {o["id"]: o["name"] for o in orgs}

    def rank(c):          # the order of agreement_matrix.png: settled claims first, then by how many camps answer
        n = sum((c["id"], cp) in pos for cp in camp_ids)
        return (STATUS_ORDER.index(c["status"]), -n, int(c["id"][1:]))

    notes = {}
    ex = os.path.join(DATA, "extracts")
    for fn in sorted(os.listdir(ex)):
        if fn.endswith(".json"):
            with open(os.path.join(ex, fn), encoding="utf-8") as f:
                j = json.load(f)
            if j["bibliographic"].get("notes"):
                notes[j["doc_id"]] = j["bibliographic"]["notes"]

    by_doc = {}
    for f in findings:
        by_doc.setdefault(f["doc_id"], []).append({"f": f["finding"], "q": f["quote"], "l": f["locator"]})

    def swatch(cid):
        hue, fill = camp_style(cid)
        return {"hue": hue, "fill": fill, "bg": {"solid": hue, "outlined": SURFACE, "tinted": tint(hue)}[fill]}

    data = {
        "meta": {"date": max(r["added"] for r in core), "repo": REPO_URL, "contact": CONTACT, "cite": cite(),
                 "n_docs_read": len(by_doc), "n_single": sum(p["scope"] == "single" for p in positions),
                 "n_people": len(people), "n_orgs": len(orgs)},
        "stance": {k: {"edge": v, "bg": tint(v, 0.26) if k != "qualifies" else "#ececec"} for k, v in STANCE_COLOR.items()},
        "status_order": [s for s in STATUS_ORDER if any(s in (c["status"], c.get("status_multi_source")) for c in claims)],
        "status_gloss": STATUS_GLOSS, "scope_mark": SCOPE_MARK, "scope_gloss": SCOPE_GLOSS, "verdict_gloss": VERDICT_GLOSS,
        "camps": [{"id": c["id"], "name": c["name"], "core": c["core_claim"], "origin": c["origin"], "sw": swatch(c["id"]),
                   "orgs": [{"n": o["name"], "t": o["type"]} for o in orgs if o["camp_id"] == c["id"]],
                   "n_people": sum(p["camp_id"] == c["id"] for p in people),
                   "n_docs": sum(p["camp_id"] == c["id"] for p in papers)} for c in camps],
        "claims": [{"id": c["id"], "topic": c["topic"], "claim": c["claim"], "status": c["status"],
                    "multi": c.get("status_multi_source") or c["status"]} for c in sorted(claims, key=rank)],
        "positions": [{"k": p["claim_id"], "c": p["camp_id"], "s": p["stance"], "scope": p["scope"] or "camp", "note": p["note"],
                       "q": p["quote"], "qd": p["quote_doc"], "loc": p["locator"], "conf": p["confidence"],
                       "docs": ids(p["evidence_doc_ids"]), "chk": p.get("check") or "not_checked", "chg": p.get("change") or "none",
                       "part": ids(p.get("partial_doc_ids")), "dis": ids(p.get("dissent_doc_ids")), "by": p.get("quote_chosen_by") or "claude",
                       "q2": p.get("quote_2", ""), "qd2": p.get("quote_doc_2", ""), "by2": p.get("quote_2_chosen_by", ""), "was": was(p)}
                      for p in positions],
        "removed": [{"k": p["claim_id"], "c": p["camp_id"], "s": p["stance"], "scope": p["scope"] or "camp", "note": p["note"],
                     "q": p["quote"], "qd": p["quote_doc"], "why": p["removed_because"]} for p in load_opt("history/positions_removed.csv")],
        "jurors": jurors, "check_gloss": CHECK_GLOSS, "change_gloss": CHANGE_GLOSS,
        "checks": [{"d": x["doc_id"], "k": x["claim_id"], "c": x["camp_id"], "kind": x["kind"], "s": x["stance"], "v": x["verdict"],
                    "q": x["quote"], "loc": x["locator"], "com": x["comment"]} for x in checks],
        "docs": {p["id"]: {"t": p["title"], "y": p["year"], "a": p["authors"], "org": org_name.get(p["org_id"], ""), "camp": p["camp_id"],
                           "url": p["url"], "why": p["why_it_matters"], "ref": p["arxiv_or_doi"], "archived": p["fetch_status"] == "ok",
                           "note": notes.get(p["id"], ""), "f": by_doc.get(p["id"], [])} for p in papers},
    }
    page = PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    page = page.replace("__INK__", INK).replace("__SOFT__", INK_SOFT).replace("__SURFACE__", SURFACE).replace("__KEEP_QUERY__", KEEP_QUERY)
    out = os.path.join(OUT, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote graph/index.html: {len(claims)} claims x {len(camps)} camps, {len(positions)} positions, "
          f"{len(checks)} checks, {len(findings)} findings, {os.path.getsize(out) / 1e6:.1f} MB")


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>AI perspectives map: where the camps agree and disagree</title>
<style>
:root { --ink: __INK__; --soft: __SOFT__; --surface: __SURFACE__; --line: #e3e3e3; --wash: #f6f6f6; }
* { box-sizing: border-box; }
html, body { height: 100%; }
body { margin: 0; font: 14px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--ink); background: var(--surface);
       display: flex; flex-direction: column; }
a { color: #1a5fb4; }
button { font: inherit; color: inherit; }
header { padding: 10px 16px 8px; border-bottom: 1px solid var(--line); }
h1 { font-size: 17px; margin: 0 0 2px; }
.sub { color: var(--soft); font-size: 13px; }
.bar { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; margin-top: 8px; font-size: 13px; }
.bar label { color: var(--soft); }
.bar select, .bar input { font: inherit; padding: 3px 6px; border: 1px solid #c9c9c9; border-radius: 4px; background: var(--surface); color: var(--ink); }
.bar input { width: 190px; }
.found { margin-top: 6px; font-size: 12.5px; color: var(--soft); }
.legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 8px; font-size: 12px; color: var(--soft); align-items: center; }
.key { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
.chip { display: inline-block; width: 26px; height: 14px; border-left: 4px solid; border-radius: 2px; }
.chip.none { border: 1px solid #e0e0e0; background: #fafafa; }
main { flex: 1; min-height: 0; display: flex; }
.wrap { flex: 1; min-width: 0; overflow: auto; }
table { border-collapse: separate; border-spacing: 0; font-size: 12px; table-layout: fixed; width: 100%; min-width: 730px; }
thead th { position: sticky; top: 0; z-index: 3; background: var(--surface); border-bottom: 1px solid #bbb; vertical-align: bottom; padding: 0; }
thead th.corner { left: 0; z-index: 5; text-align: left; padding: 6px 10px; font-weight: 400; color: var(--soft); }
th.camp button { all: unset; cursor: pointer; display: block; box-sizing: border-box; width: 100%; padding: 6px 1px 5px; text-align: center; font-size: 10px; line-height: 1.2; color: var(--ink); font-weight: 400; overflow-wrap: break-word; hyphens: manual; }
th.camp button b { display: block; font-size: 12px; }
th.camp button:hover, th.camp button:focus-visible, th.claim button:hover, th.claim button:focus-visible { background: var(--wash); }
.sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 3px; vertical-align: -1px; }
tbody th.claim { position: sticky; left: 0; z-index: 2; background: var(--surface); text-align: left; font-weight: 400; padding: 0; border-bottom: 1px solid var(--line); border-right: 1px solid #bbb; }
th.claim button { all: unset; cursor: pointer; display: block; padding: 5px 10px; }
th.claim .id { font-weight: 700; margin-right: 6px; }
th.claim .meta { display: block; color: var(--soft); font-size: 11px; margin-top: 1px; }
tr.group th { text-align: left; background: var(--wash); padding: 5px 0; font-size: 12px; font-weight: 400; color: var(--soft); border-bottom: 1px solid var(--line); }
tr.group th div { position: sticky; left: 0; display: inline-block; padding: 0 10px; max-width: 92vw; }
tr.group th b { color: var(--ink); }
td { padding: 2px 1px; border-bottom: 1px solid var(--line); height: 1px; }
td .cell { display: flex; flex-direction: column; justify-content: center; box-sizing: border-box; width: 100%; min-width: 0; overflow: hidden; height: 100%; min-height: 38px; padding: 2px 1px 2px 3px;
           border: 0; border-left: 4px solid; border-radius: 3px; cursor: pointer; font-size: 10.5px; line-height: 1.15; text-align: left; color: var(--ink); }
td .cell i { font-size: 9px; color: #444; }
td .cell { position: relative; }
td .cell .rd { font-size: 9px; color: #333; }
td .cell .chg { position: absolute; top: 0; right: 2px; font-size: 10px; font-weight: 700; line-height: 1.1; }
td .cell.split { background-image: repeating-linear-gradient(135deg, rgba(255,255,255,.75) 0 4px, transparent 4px 9px); }
td .cell.unresolved { border-top: 1px dashed #555; border-right: 1px dashed #555; border-bottom: 1px dashed #555; }
body.multi td .cell.single { opacity: .3; }
td .cell:hover, td .cell:focus-visible { outline: 2px solid var(--ink); outline-offset: -1px; }
td .cell.sel { outline: 3px solid var(--ink); outline-offset: -1px; }
td .cell.hit { box-shadow: inset 0 0 0 2px var(--ink); }
td.none > div { box-sizing: border-box; width: 100%; min-height: 38px; height: 100%; background: #fafafa; border: 1px solid #efefef; border-radius: 3px; }
tr.selrow th.claim, th.selcol { background: #fff8e1 !important; }
aside { width: 440px; flex: none; overflow: auto; border-left: 1px solid #bbb; padding: 12px 16px 28px; background: var(--surface); }
aside h2 { font-size: 15px; margin: 0 0 6px; padding-right: 60px; }
aside h3 { font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: var(--soft); margin: 18px 0 6px; font-weight: 600; }
aside p { margin: 6px 0; }
aside ul { margin: 6px 0; padding-left: 18px; }
aside li { margin: 5px 0; }
.back { position: sticky; top: 0; float: right; margin: -4px -6px 0 8px; border: 1px solid #c9c9c9; background: var(--surface); border-radius: 4px; padding: 2px 8px; cursor: pointer; font-size: 12px; }
.tag { display: inline-block; border: 1px solid #c4c4c4; border-radius: 10px; padding: 0 8px; font-size: 11.5px; color: #333; margin-right: 4px; white-space: nowrap; }
.stance { display: inline-block; border-left: 4px solid; border-radius: 2px; padding: 1px 8px 1px 6px; font-weight: 600; font-size: 12.5px; margin-right: 6px; }
blockquote { margin: 8px 0; padding: 6px 10px; border-left: 3px solid #bdbdbd; background: var(--wash); font-size: 13px; }
blockquote footer { color: var(--soft); font-size: 12px; margin-top: 4px; }
.lnk { all: unset; cursor: pointer; color: #1a5fb4; text-decoration: underline; }
.lnk:focus-visible { outline: 2px solid var(--ink); }
.muted { color: var(--soft); font-size: 12.5px; }
.item { border-top: 1px solid var(--line); padding: 8px 0; }
ul.docs { list-style: none; padding: 0; margin: 6px 0; }
ul.docs li { border-top: 1px solid var(--line); padding: 5px 0; }
ul.docs .lnk { display: block; }
#tip { position: fixed; z-index: 20; max-width: 340px; background: var(--ink); color: #fff; font-size: 12px; line-height: 1.35; padding: 7px 9px; border-radius: 5px; pointer-events: none; }
#tip b { display: block; }
#tip span { color: #d6d6d6; }
aside[hidden] { display: none; }
@media (max-width: 900px) { aside { position: fixed; inset: 0; width: auto; z-index: 30; } }
@media (max-width: 700px) { thead th.corner { font-size: 11px; padding: 6px; } th.claim button { padding: 5px 6px; font-size: 12px; } }
/* Compact form, when a camp's column is too narrow for words: S / Q / D with the marks of the static matrix, and the camp's ID alone. */
.l { display: none; }
body.compact .w { display: none; }
body.compact .l { display: inline; }
body.compact th.camp button b { display: flex; flex-direction: column; align-items: center; gap: 2px; }
body.compact th.camp .sw { margin: 0; }
body.compact td .cell { align-items: center; justify-content: center; min-height: 30px; padding: 2px 0; font-size: 12.5px; font-weight: 600; }
body.compact td .cell .rd { font-size: 8px; font-weight: 400; line-height: 1; }
body.compact td .cell .mk { font-size: 12.5px; font-weight: 400; margin-left: 1px; }
body.compact td.none > div { min-height: 30px; }
</style>
</head>
<body>
<header>
  <h1>AI perspectives map: where the camps agree and disagree</h1>
  <div class="sub" id="sub"></div>
  <div class="bar">
    <label>Topic <select id="f-topic"><option value="">all topics</option></select></label>
    <label>Status <select id="f-status"><option value="">any status</option></select></label>
    <label>Search <input id="f-q" type="search" placeholder="claim, document or author"></label>
    <label>Group rows by <select id="f-group"><option value="status">status</option><option value="topic">topic</option></select></label>
    <label>Status from <select id="f-multi"><option value="">all positions</option><option value="1">positions with more than one source</option></select></label>
    <span id="count" class="muted"></span>
    <span style="flex:1"></span>
    <button class="lnk" id="about">How to read this</button>
    <a href="connections.html">Network of organizations, people and documents</a>
    <a href="claims_graph.html">Claims graph</a>
    <a id="repo" href="#" target="_blank" rel="noopener noreferrer">Data and methods</a>
  </div>
  <div class="found" id="found" role="status" hidden></div>
  <div class="legend" id="legend"></div>
</header>
<main>
  <div class="wrap"><table id="m" aria-label="Claims in rows, camps in columns; each cell is the camp's stance on the claim"></table></div>
  <aside id="panel" aria-live="polite"></aside>
</main>
<div id="tip" hidden></div>
<script>
const D = __DATA__;
const camp = Object.fromEntries(D.camps.map(c => [c.id, c]));
const claim = Object.fromEntries(D.claims.map(c => [c.id, c]));
const pos = {}; for (const p of D.positions) pos[p.k + "/" + p.c] = p;
const LETTER = { supports: "S", qualifies: "Q", disputes: "D" }, SYMBOL = { split: "÷", dissent: "†", single: "¹" };   // as in agreement_matrix.png
// Where a long word in a camp's name may break in a narrow column header. A word that is not listed breaks wherever it has to.
const BREAKS = ["Measure-ment", "eco-sys-tem", "tech-nol-ogy", "Econ-o-mists", "econ-o-mists", "Tech-ni-cal", "dis-senters", "para-digm",
  "socio-tech-ni-cal", "Prac-ti-tion-ers", "inde-pen-dent", "ob-servers", "Fron-tier", "build-ers", "Exis-ten-tial", "advo-cates",
  "Accel-er-a-tion-ists", "opti-mists", "Na-tional", "secu-rity", "geo-po-lit-i-cal", "strate-gists", "Gover-nance", "regu-la-tors",
  "stan-dards", "Trans-for-ma-tive", "wel-fare", "Cre-ators", "hold-ers", "orga-nized", "major-ity", "devel-op-ment", "human-ist", "insti-tu-tions"];
const SOFT = Object.fromEntries(BREAKS.map(b => [b.replaceAll("-", ""), b.replaceAll("-", "\u00ad")]));
const soft = name => name.replace(/[A-Za-z]+/g, w => SOFT[w] || w);
const checks = {}; for (const x of D.checks) (checks[x.k + "/" + x.c] = checks[x.k + "/" + x.c] || []).push(x);
const state = { topic: "", status: "", q: "", group: "status", multi: false, hide: true };   // "How to read this" opens the help
// The independent check: who reads a cited document as the cell's stance. In words, and for the compact form in marks (C Claude, ● an outside model).
const READERS = { three_readers: "3 readers", outside_agree: "2 outside", two_of_three: "Claude + 1", split_confirmed: "split seen", unresolved: "unresolved", not_checked: "" };
const READERS_L = { three_readers: "C●●", outside_agree: "●●", two_of_three: "C●", split_confirmed: "÷●", unresolved: "?", not_checked: "" };
const CHANGED = { stance_changed: "Δ", unsplit: "Δ", added: "+" };
const CHECKED = D.positions.some(p => p.chk !== "not_checked");
const st = c => state.multi ? c.multi : c.status;                    // the status in use: from all positions, or without one-source rows
const ORDER = Object.fromEntries(D.status_order.map((s, i) => [s, i]));
const juror = n => { const j = D.jurors.find(x => x.name === n); return n === "claude" || !n ? "Claude" : j ? `${j.model}, an outside model` : n; };
const $ = id => document.getElementById(id);

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  for (const kid of kids.flat(3)) if (kid != null && kid !== false) e.append(kid);
  return e;
}
const go = id => { location.hash = id; };
const link = (text, id) => h("button", { class: "lnk", onclick: () => go(id) }, text);
// A note names a document its row does not cite by the document's ID, and other rows by claim or camp ID.
// Show a document as its title and year, and make every ID a link to its view.
function rich(text) {
  const out = []; let last = 0;
  for (const m of (text || "").matchAll(/\b(D_[A-Z0-9_]+|K\d\d|C\d{1,2})\b/g)) {
    const id = m[1], d = D.docs[id];
    if (!(d || claim[id] || camp[id])) continue;
    const paren = text[m.index - 1] === "(";
    const label = !d ? id : !d.y ? d.t : paren ? `${d.t}, ${d.y}` : `${d.t} (${d.y})`;
    out.push(text.slice(last, m.index), link(label, id)); last = m.index + id.length;
  }
  out.push((text || "").slice(last)); return out;
}
const richText = text => rich(text).map(x => typeof x === "string" ? x : x.textContent).join("");
const tally = k => { const s = D.camps.map(c => pos[k + "/" + c.id]).filter(p => p && !(state.multi && p.scope === "single")).map(p => p.s);
  return ["supports", "qualifies", "disputes"].map(w => [s.filter(x => x === w).length, w]).filter(x => x[0]).map(x => x[0] + " " + x[1]).join(", "); };
const swatch = c => h("span", { class: "sw", style: `background:${c.sw.bg};border:${c.sw.fill === "solid" ? "1px solid " : c.sw.fill === "outlined" ? "3px solid " : "3px dotted "}${c.sw.hue}` });
const stanceTag = s => h("span", { class: "stance", style: `border-color:${D.stance[s].edge};background:${D.stance[s].bg}` }, s);
const scopeText = p => p.scope === "camp" ? null : h("span", { class: "tag", title: D.scope_gloss[p.scope] }, D.scope_mark[p.scope]);

/* ---------- the matrix ---------- */
/* The search box finds a claim by its words and a document by its title, authors, publishing organization or ID.
   A claim is listed when its words match or when one of its positions cites a document that matches.
   Case and accents are ignored, so "scholkopf" finds Schölkopf. */
const fold = s => String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const cites = {};   // document -> the positions that cite it as evidence
for (const p of D.positions) for (const d of p.docs) (cites[d] = cites[d] || []).push(p);
const hay = {};     // document -> the text the search looks in
for (const id in D.docs) { const d = D.docs[id]; hay[id] = fold(id + " " + d.t + " " + d.a + " " + d.org); }
let found = [], hits = new Set();   // the documents the search found, and the cells that cite one
function search(q) {
  found = !q ? [] : Object.keys(D.docs).filter(id => hay[id].includes(q))
    .sort((a, b) => (cites[b] || []).length - (cites[a] || []).length || D.docs[a].t.localeCompare(D.docs[b].t));
  hits = new Set(); for (const d of found) for (const p of cites[d] || []) hits.add(p.k + "/" + p.c);
}
function rows() {
  const q = fold(state.q.trim()); search(q);
  let r = D.claims.filter(c => (!state.topic || c.topic === state.topic) && (!state.status || st(c) === state.status)
    && (!q || fold(c.id + " " + c.claim + " " + c.topic).includes(q) || D.camps.some(cp => hits.has(c.id + "/" + cp.id))));
  if (state.group === "topic") r = r.slice().sort((a, b) => a.topic.localeCompare(b.topic) || a.id.localeCompare(b.id));
  else if (state.multi) r = r.slice().sort((a, b) => ORDER[a.multi] - ORDER[b.multi]);   // a stable sort: the built order holds within a status
  return r;
}
function drawMatrix() {
  untip();
  const t = $("m"); t.replaceChildren();
  t.append(h("colgroup", {}, h("col", { id: "col-claim" }), D.camps.map(() => h("col"))));
  const head = h("tr", {}, h("th", { class: "corner", scope: "col" }, "Claim. Click a cell for the quote, a claim or a camp for its overview."));
  for (const c of D.camps) head.append(h("th", { class: "camp", scope: "col", "data-camp": c.id },
    h("button", { onclick: () => go(c.id), title: `${c.id} ${c.name}. ${c.core}`, "aria-label": `${c.id} ${c.name}` }, h("b", {}, swatch(c), c.id), h("span", { class: "w" }, soft(c.name)))));
  t.append(h("thead", {}, head));
  const body = h("tbody"); let prev = null; const list = rows();
  const grp = c => state.group === "status" ? st(c) : c.topic;
  document.body.classList.toggle("multi", state.multi);
  for (const c of list) {
    const g = grp(c);
    if (g !== prev) {
      const n = list.filter(x => grp(x) === g).length;
      body.append(h("tr", { class: "group" }, h("th", { colspan: D.camps.length + 1, scope: "colgroup" }, h("div", {},
        h("b", {}, g), state.group === "status" ? ": " + D.status_gloss[g] : "", ` (${n} claim${n === 1 ? "" : "s"})`))));
      prev = g;
    }
    const tr = h("tr", { "data-claim": c.id }, h("th", { class: "claim", scope: "row" }, h("button", { onclick: () => go(c.id) },
      h("span", { class: "id" }, c.id), c.claim,
      h("span", { class: "meta" }, (state.group === "status" ? c.topic : st(c)) + " · " + tally(c.id)))));
    for (const cp of D.camps) {
      const p = pos[c.id + "/" + cp.id];
      if (!p) { tr.append(h("td", { class: "none" }, h("div", { role: "img", "aria-label": cp.id + ": no stated position" }))); continue; }
      const b = h("button", { class: "cell" + (p.scope === "split" ? " split" : "") + (p.scope === "single" ? " single" : "") + (p.chk === "unresolved" ? " unresolved" : "") + (hits.has(c.id + "/" + cp.id) ? " hit" : ""),
        "data-key": c.id + "/" + cp.id, style: `border-color:${D.stance[p.s].edge};background-color:${D.stance[p.s].bg}`,
        "aria-label": `${c.id}, ${cp.id} ${cp.name}: ${p.s}${p.scope === "camp" ? "" : ", " + D.scope_mark[p.scope]}`
          + (CHECKED ? ". Independent check: " + D.check_gloss[p.chk] + (D.change_gloss[p.chg] ? "; " + D.change_gloss[p.chg] : "") : "")
          + (hits.has(c.id + "/" + cp.id) ? ". Cites a document the search found" : ""),
        onclick: () => go(c.id + "/" + cp.id) }, h("span", { class: "w" }, p.s), p.scope === "camp" ? null : h("i", { class: "w" }, D.scope_mark[p.scope]),
        h("span", { class: "l", "aria-hidden": "true" }, LETTER[p.s], p.scope === "camp" ? null : h("span", { class: "mk" }, SYMBOL[p.scope])),
        READERS[p.chk] ? [h("span", { class: "w rd", "aria-hidden": "true" }, READERS[p.chk]), h("span", { class: "l rd", "aria-hidden": "true" }, READERS_L[p.chk])] : null,
        CHANGED[p.chg] ? h("span", { class: "chg", "aria-hidden": "true" }, CHANGED[p.chg]) : null);
      b.addEventListener("mouseenter", () => tip(b, cp, p)); b.addEventListener("focus", () => tip(b, cp, p));
      b.addEventListener("mouseleave", untip); b.addEventListener("blur", untip);
      tr.append(h("td", {}, b));
    }
    body.append(tr);
  }
  if (!list.length) body.append(h("tr", {}, h("th", { class: "claim", colspan: D.camps.length + 1 }, h("button", {}, "No claim matches these filters."))));
  t.append(body);
  $("count").textContent = `${list.length} of ${D.claims.length} claims`;
  drawFound(list);
  fit(); mark();
}
/* Under the filters: the documents the search found, each a link to its page, and how many cells cite one. */
function drawFound(list) {
  const f = $("found"); f.replaceChildren(); f.hidden = !found.length; if (!found.length) return;
  const SHOW = 6, one = found.length === 1, short = t => t.length > 70 ? t.slice(0, 67).trimEnd() + "…" : t;
  const shown = list.reduce((n, c) => n + D.camps.filter(cp => hits.has(c.id + "/" + cp.id)).length, 0), hidden = hits.size - shown;
  f.append(h("span", {}, one ? "1 document matches: " : `${found.length} documents match: `,
    found.slice(0, SHOW).map((id, i) => { const d = D.docs[id], t = short(d.t); return [i ? " · " : "", link(t, id), t.includes(d.y) ? "" : ` (${d.y})`]; }),
    found.length > SHOW ? ` · and ${found.length - SHOW} more (type more to narrow the list)` : "",
    !hits.size ? `. No position cites ${one ? "it" : "any of them"}.`
      : !shown ? `. The ${hidden === 1 ? "cell that cites" : hidden + " cells that cite"} ${one ? "it" : "one of them"} ${hidden === 1 ? "is" : "are"} in claims that the other filters hide.`
      : `. Outlined: the ${shown === 1 ? "cell that cites" : shown + " cells that cite"} ${one ? "it" : "one of them"}.`
        + (hidden ? ` ${hidden} more ${hidden === 1 ? "is" : "are"} in claims that the other filters hide.` : "")));
}
/* Every camp stays on screen: the claim column takes about a quarter of the width and the camps share the rest.
   When a camp's column gets too narrow for words, the page switches to the compact form. */
function fit() {
  const w = document.querySelector(".wrap").clientWidth, col = $("col-claim"); if (!col || !w) return;
  const claimW = Math.round(Math.max(170, Math.min(360, w * 0.24)));
  col.style.width = claimW + "px";
  document.body.classList.toggle("compact", (Math.max(w, 730) - claimW) / D.camps.length < 60);
}
function tip(el, cp, p) {
  const t = $("tip"); const full = richText(p.note); const note = full.length > 230 ? full.slice(0, 228) + "…" : full;
  const chk = !CHECKED ? "" : "  Check: " + D.check_gloss[p.chk] + (D.change_gloss[p.chg] ? "; " + D.change_gloss[p.chg] : "") + ".";
  t.replaceChildren(h("b", {}, `${cp.id} ${cp.name}: ${p.s}` + (p.scope === "camp" ? "" : ` (${D.scope_mark[p.scope]})`)), note, h("span", {}, chk + "  Click for the quote."));
  t.hidden = false;
  const r = el.getBoundingClientRect(), w = t.offsetWidth, ht = t.offsetHeight;
  let x = r.left + r.width / 2 - w / 2, y = r.bottom + 6;
  x = Math.max(6, Math.min(x, innerWidth - w - 6)); if (y + ht > innerHeight - 6) y = r.top - ht - 6;
  t.style.left = x + "px"; t.style.top = y + "px";
}
function untip() { $("tip").hidden = true; }

/* ---------- the panel ---------- */
function docLine(id) {
  const d = D.docs[id]; if (!d) return id;
  return [link(d.t, id), ` (${d.y})`, d.org ? " · " + d.org : ""];
}
function quoteBlock(q, docId, loc, by) {
  const d = D.docs[docId];
  return h("blockquote", {}, "“" + q + "”", h("footer", {}, d ? [link(d.t, docId), ` (${d.y})`] : docId, loc ? ", " + loc : "",
    d && d.url ? [" · ", h("a", { href: d.url, target: "_blank", rel: "noopener noreferrer" }, "source")] : null,
    by && CHECKED ? " · quote chosen by " + juror(by) : null));
}
function docList(title, gloss, list, all, p) {
  if (!list.length) return [];
  return [h("h3", {}, `${title} (${list.length})`), gloss ? h("p", { class: "muted" }, gloss) : null,
    list.map(d => { const mine = all.filter(x => x.d === d);
      return h("div", { class: "item" }, h("div", {}, docLine(d), d === p.qd ? h("span", { class: "muted" }, "  · source of the quote above") : d === p.qd2 ? h("span", { class: "muted" }, "  · source of the second quote") : null),
        mine.length ? mine.map(x => checkItem(x, false, d === p.qd ? p.q : null)) : (d === p.qd ? null : h("p", { class: "muted" }, D.docs[d] && !D.docs[d].archived ? "Not archived (a book or a page that could not be fetched), so no check." : "No separate check by Claude recorded."))); })];
}
function checkItem(x, withDoc, shown) {
  return h("div", { class: "item" }, withDoc ? h("div", {}, docLine(x.d)) : null,
    h("div", {}, h("span", { class: "tag", title: D.verdict_gloss[x.v] || "" }, x.v.replace("_", " ")), h("span", { class: "muted" }, D.verdict_gloss[x.v] || "")),
    x.q && x.q !== shown ? h("blockquote", {}, "“" + x.q + "”", x.loc ? h("footer", {}, x.loc) : null) : null,
    x.com ? h("p", { class: "muted" }, rich(x.com)) : null);
}
function viewPosition(k, c) {
  const p = pos[k + "/" + c], cp = camp[c], cl = claim[k]; const out = [];
  out.push(h("h2", {}, link(cp.id + " " + cp.name, c)));
  out.push(h("p", {}, stanceTag(p.s), scopeText(p), p.scope === "camp" ? null : h("span", { class: "muted" }, D.scope_gloss[p.scope])));
  out.push(h("p", {}, h("b", {}, link(cl.id, k)), " ", cl.claim));
  if (CHECKED) out.push(h("p", {}, h("span", { class: "tag" }, READERS[p.chk] || "not checked"),
    D.change_gloss[p.chg] ? h("span", { class: "tag" }, (CHANGED[p.chg] ? CHANGED[p.chg] + " " : "") + p.chg.replaceAll("_", " ")) : null,
    h("span", { class: "muted" }, "Independent check: " + D.check_gloss[p.chk] + (D.change_gloss[p.chg] ? "; " + D.change_gloss[p.chg] : "") + ".")));
  out.push(h("h3", {}, "The camp's position"), h("p", {}, rich(p.note)));
  if (p.q) out.push(quoteBlock(p.q, p.qd, p.loc, p.by));
  if (p.q2) out.push(quoteBlock(p.q2, p.qd2, "", p.by2));
  out.push(h("p", { class: "muted" }, p.conf === "verified" ? "Each quote was found by a script in the archived text of its source. Whether it amounts to “" + p.s + "” is a reading by AI models, not by a person."
    : "This position has not been checked against the text of its source."));
  if (p.was) {
    const w = p.was;
    out.push(h("h3", {}, "Before the independent check"),
      h("p", {}, stanceTag(w.s), w.scope === "camp" ? null : h("span", { class: "tag" }, D.scope_mark[w.scope]), h("span", { class: "muted" }, "as Claude coded it, citing " + w.docs.length + (w.docs.length === 1 ? " document." : " documents."))),
      w.q && (w.q !== p.q || w.qd !== p.qd) ? quoteBlock(w.q, w.qd, "", "claude") : null);
  }
  const all = checks[k + "/" + c] || []; const cited = new Set([...p.docs, ...p.part, ...p.dis]);
  out.push(docList("Documents cited for this position", "", p.docs, all, p));
  out.push(docList("Documents that take another position short of the opposite", "They address the claim, but not with the row's stance, so they are kept apart from the evidence.", p.part, all, p));
  out.push(docList("Documents read as the opposite stance", "", p.dis, all, p));
  const others = all.filter(x => !cited.has(x.d));
  if (others.length) {
    out.push(h("h3", {}, `Also read against this claim for ${c} (${others.length})`),
      h("p", { class: "muted" }, "Documents that were checked and are not part of the evidence, either because they do not state the stance or because they add a view no row records."));
    for (const x of others) out.push(checkItem(x, true));
  }
  return out;
}
function viewClaim(k) {
  const cl = claim[k]; const out = [h("h2", {}, cl.id + "  " + cl.claim)];
  out.push(h("p", {}, h("span", { class: "tag" }, cl.topic), h("span", { class: "tag" }, cl.status), h("span", { class: "muted" }, D.status_gloss[cl.status])));
  if (cl.multi !== cl.status) out.push(h("p", { class: "muted" }, "Counting only positions with more than one source, the status is ", h("span", { class: "tag" }, cl.multi), D.status_gloss[cl.multi] + "."));
  const ps = D.camps.map(c => pos[k + "/" + c.id]).filter(Boolean);
  out.push(h("p", { class: "muted" }, `${ps.length} of ${D.camps.length} camps have a stated position: ${tally(k)}. A camp that is not listed has no document that states one.`));
  for (const w of ["supports", "qualifies", "disputes"]) {
    const g = ps.filter(p => p.s === w); if (!g.length) continue;
    out.push(h("h3", {}, `${w} (${g.length})`));
    for (const p of g) out.push(h("div", { class: "item" }, h("div", {}, link(p.c + " " + camp[p.c].name, k + "/" + p.c), " ", scopeText(p)), h("p", {}, rich(p.note))));
  }
  const gone = D.removed.filter(p => p.k === k);
  if (gone.length) {
    out.push(h("h3", {}, `Removed by the independent check (${gone.length})`),
      h("p", { class: "muted" }, "Positions the map had before the check. No cited document was read as taking a position on the claim, so the cell is now empty. The row is kept in data/history/positions_removed.csv."));
    for (const p of gone) out.push(h("div", { class: "item" }, h("div", {}, link(p.c + " " + camp[p.c].name, p.c), " ", stanceTag(p.s)), h("p", {}, rich(p.note)), p.q ? quoteBlock(p.q, p.qd, "", "claude") : null));
  }
  return out;
}
function viewCamp(c) {
  const cp = camp[c]; const out = [h("h2", {}, swatch(cp), cp.id + " " + cp.name)];
  out.push(h("p", {}, cp.core), h("p", { class: "muted" }, "Origin: " + cp.origin));
  out.push(h("p", { class: "muted" }, `${cp.orgs.length} organizations, ${cp.n_people} people and ${cp.n_docs} documents are filed under this camp. The camp is this map's classification from the cited documents, not a self-description.`));
  const ps = D.claims.map(cl => pos[cl.id + "/" + c]).filter(Boolean);
  out.push(h("h3", {}, `Positions (${ps.length})`));
  out.push(h("ul", {}, ps.map(p => h("li", {}, stanceTag(p.s), link(p.k, p.k + "/" + c), " ", claim[p.k].claim, " ", scopeText(p)))));
  out.push(h("h3", {}, `Organizations (${cp.orgs.length})`), h("ul", {}, cp.orgs.map(o => h("li", {}, o.n, h("span", { class: "muted" }, "  " + o.t)))));
  const ds = Object.keys(D.docs).filter(id => D.docs[id].camp === c)
    .sort((a, b) => String(D.docs[b].y).localeCompare(String(D.docs[a].y)) || D.docs[a].t.localeCompare(D.docs[b].t));
  out.push(h("h3", {}, `Documents (${ds.length})`),
    h("p", { class: "muted" }, "Newest first. A document without a count is filed under the camp and cited in no position."),
    h("ul", { class: "docs" }, ds.map(id => { const d = D.docs[id], n = (cites[id] || []).length;
      return h("li", {}, link(d.t, id), h("div", { class: "muted" }, [d.a, d.y, n ? `cited in ${n} position${n === 1 ? "" : "s"}` : ""].filter(Boolean).join(" · "))); })));
  out.push(h("p", {}, "People and career links are in the ", h("a", { href: "connections.html" }, "network view"), "."));
  return out;
}
function viewDoc(id) {
  const d = D.docs[id]; const out = [h("h2", {}, d.t)];
  out.push(h("p", {}, d.a, d.a ? " · " : "", d.y, d.org ? " · " + d.org : "", d.camp ? [" · ", link(d.camp, d.camp)] : null));
  out.push(h("p", {}, d.url ? h("a", { href: d.url, target: "_blank", rel: "noopener noreferrer" }, "Open the source") : null, d.ref ? h("span", { class: "muted" }, "  " + d.ref) : null));
  if (d.why) out.push(h("p", {}, d.why));
  out.push(h("p", { class: "muted" }, d.archived ? "The quotes below were checked against an archived copy of this document." : "This document is recorded but not archived (a book, or a page that could not be fetched), so nothing here was checked against its text."));
  if (d.note) out.push(h("h3", {}, "About the archived copy"), h("p", { class: "muted" }, rich(d.note)));
  const cites = D.positions.filter(p => p.docs.includes(id));
  if (cites.length) out.push(h("h3", {}, `Positions that cite it (${cites.length})`),
    h("ul", {}, cites.map(p => h("li", {}, stanceTag(p.s), link(p.k + " · " + p.c, p.k + "/" + p.c), " ", claim[p.k].claim))));
  const aside = D.positions.filter(p => p.part.includes(id) || p.dis.includes(id));
  if (aside.length) out.push(h("h3", {}, `Positions it is kept apart from (${aside.length})`),
    h("p", { class: "muted" }, "It addresses the claim, but not with the row's stance: in part, with another position, or with the opposite one."),
    h("ul", {}, aside.map(p => h("li", {}, stanceTag(p.s), link(p.k + " · " + p.c, p.k + "/" + p.c), " ", claim[p.k].claim, h("span", { class: "muted" }, p.dis.includes(id) ? "  · read as the opposite" : "  · in part or another position")))));
  if (d.f.length) { out.push(h("h3", {}, `Key findings (${d.f.length})`));
    for (const f of d.f) out.push(h("div", { class: "item" }, h("p", {}, f.f), f.q ? h("blockquote", {}, "“" + f.q + "”", f.l ? h("footer", {}, f.l) : null) : null)); }
  return out;
}
function viewAbout() {
  const m = D.meta;
  return [h("h2", {}, "How to read this"),
    h("p", {}, "Each row is a claim about AI. Each column is a camp. A camp is a group of organizations and people who share a perspective; the word does not imply opposing sides. A coloured cell says that documents published by the camp's members support, qualify or dispute the claim. An empty cell means no document states a position. It does not mean the camp has no view."),
    h("p", {}, "Click a cell for the note, the quote and its source. Click a claim or a camp for its overview; a camp's overview lists its documents."),
    h("p", {}, "The search box finds a claim by its words, and a document by its title, its authors or the organization that published it. The documents it finds are named under the filters, and the cells that cite one are outlined."),
    h("h3", {}, "How it was made"),
    h("p", {}, `The map started from a seed written by a person: a list of camps with their definitions, rules for the agents and examples of how to extract information from a document. AI agents (Claude Code with Claude Opus subagents) extended it under that person's direction: they added further camps, and the organizations, people, documents, claims and positions. They read ${m.n_docs_read} archived documents and chose the quotes. A script checks that every quote is in the archived text of its source.`),
    h("p", {}, "The script cannot check meaning. Whether a quote amounts to “supports” or “disputes”, and which camp an organization belongs to, is an agent's reading. A person reviewed the data and did not audit it row by row."),
    CHECKED ? [h("h3", {}, "The independent check"),
      h("p", {}, `Two models from other companies (${D.jurors.map(j => j.model).join(" and ")}) read the cited documents against every claim without seeing the camp, the stance or the quote the map had recorded. Fixed rules then compared their readings with Claude's. Claude has no vote on the documents of camp C7, which Anthropic belongs to.`),
      h("p", {}, "The small line in a cell says who reads a cited document as the cell's stance. In the compact form C stands for Claude and ● for an outside model. Where the check replaced a quote or added a cell, an outside model chose the quote; the cell names the model under each quote."),
      h("ul", {}, ["three_readers", "outside_agree", "two_of_three", "split_confirmed", "unresolved", "not_checked"].map(c => { const n = D.positions.filter(p => p.chk === c).length;
        return n ? h("li", {}, h("b", {}, `${READERS[c] || "no line"} (${READERS_L[c] || "no mark"}), ${n} cells: `), D.check_gloss[c] + ".") : null; })),
      h("p", {}, `Δ marks the ${D.positions.filter(p => CHANGED[p.chg] === "Δ").length} cells whose stance the check changed or whose split it resolved, + the ${D.positions.filter(p => p.chg === "added").length} cells it added. ${D.removed.length} positions were removed; each is listed under its claim. A changed cell shows what it said before.`),
      h("p", {}, "Agreement between three models is not proof. No person has audited the corrected rows.")] : null,
    h("h3", {}, "Limits"),
    h("ul", {},
      h("li", {}, "The map started from one person's list of camps. Agents searched for missing camps, and took the organizations, people, documents and claims from searches and from what the language model knows. There is no sampling frame."),
      h("li", {}, "The matrix counts camps. It does not measure how many people hold a view."),
      h("li", {}, `${m.n_single} of ${D.positions.length} positions rest on one organization or author team and are marked “one source”.`),
      h("li", {}, "Anthropic builds the model that did the work, and it is one of the organizations in camp C7."),
      h("li", {}, `It is a snapshot of ${m.date}. Roles and web pages change.`)),
    h("h3", {}, "People and corrections"),
    h("p", {}, "A camp is this map's classification from the cited documents. It is not a self-description, and the people and organizations in it may not agree with it."),
    h("p", {}, "If a row about you or your organization is wrong, or you want it removed, write to ", h("a", { href: "mailto:" + m.contact }, m.contact), " or open an issue in the ", h("a", { href: m.repo, target: "_blank", rel: "noopener noreferrer" }, "repository"), "."),
    h("h3", {}, "How to cite"),
    h("p", {}, m.cite),
    h("h3", {}, "Licence"),
    h("p", {}, "Data and charts: CC BY 4.0. Quotations remain the work of their authors and are reproduced as short excerpts with their source. The tables, the scripts and the full method are in the ", h("a", { href: m.repo, target: "_blank", rel: "noopener noreferrer" }, "repository"), ".")];
}
function route() {
  const id = decodeURIComponent(location.hash.slice(1)); const panel = $("panel"); let v = null, about = false;
  if (pos[id]) { const [k, c] = id.split("/"); v = viewPosition(k, c); }
  else if (claim[id]) v = viewClaim(id);
  else if (camp[id]) v = viewCamp(id);
  else if (D.docs[id]) v = viewDoc(id);
  else { v = viewAbout(); about = true; }
  panel.hidden = about && state.hide;
  const close = about ? () => { state.hide = true; route(); } : () => go("");
  panel.replaceChildren(h("button", { class: "back", onclick: close }, about ? "Hide ✕" : "Close ✕"), ...v.flat(3).filter(x => x != null && x !== false));
  panel.scrollTop = 0; mark();
}
function mark() {
  const id = decodeURIComponent(location.hash.slice(1));
  document.querySelectorAll(".sel, .selrow, .selcol").forEach(e => e.classList.remove("sel", "selrow", "selcol"));
  const [k, c] = pos[id] ? id.split("/") : [claim[id] ? id : null, camp[id] ? id : null];
  if (pos[id]) { const b = document.querySelector(`[data-key="${id}"]`); if (b) b.classList.add("sel"); }
  if (k) { const r = document.querySelector(`tr[data-claim="${k}"]`); if (r) r.classList.add("selrow"); }
  if (c) { const t = document.querySelector(`th[data-camp="${c}"]`); if (t) t.classList.add("selcol"); }
}

/* ---------- start ---------- */
$("sub").textContent = `${D.claims.length} claims, ${D.camps.length} camps, ${D.positions.length} positions, each with a quote found in its source. Snapshot of ${D.meta.date}. AI agents built the map from a person's seed; a person reviewed it and did not audit every row.`;
$("repo").href = D.meta.repo + "#how-the-map-was-made";
for (const t of [...new Set(D.claims.map(c => c.topic))].sort()) $("f-topic").append(h("option", { value: t }, t));
for (const s of D.status_order) $("f-status").append(h("option", { value: s }, s));
$("legend").append(
  ...["supports", "qualifies", "disputes"].map(s => h("span", { class: "key" }, h("span", { class: "chip", style: `border-color:${D.stance[s].edge};background:${D.stance[s].bg}` }), h("b", { class: "l" }, LETTER[s]), s)),
  h("span", { class: "key" }, h("span", { class: "chip none" }), "no stated position"),
  h("span", { class: "w" }, "“camp split”: members disagree · “with dissent”: a named member dissents · “one source”: one organization or author team"),
  h("span", { class: "l" }, "÷ camp split: members disagree · † with dissent: a named member dissents · ¹ one source: one organization or author team · a camp's ID shows its name on hover"),
  h("span", {}, "A camp is a group of organizations and people who share a perspective; the word does not imply opposing sides. The square beside a camp's ID is its mark in the network views."),
  CHECKED ? h("span", { class: "w" }, "Independent check, who reads a cited document as the cell's stance: “3 readers” Claude and both outside models · “2 outside” both outside models · “Claude + 1” Claude and one of them · “split seen” the readers find the camp's split · “unresolved” stance left as coded · Δ stance changed or split resolved by the check · + added by the check · striped: camp split") : null,
  CHECKED ? h("span", { class: "l" }, "Independent check, who reads a cited document as the cell's stance: C Claude, ● an outside model · ÷● the readers find the camp's split · ? unresolved, stance left as coded · Δ stance changed or split resolved by the check · + added by the check · striped: camp split") : null);
$("f-topic").onchange = e => { state.topic = e.target.value; drawMatrix(); };
$("f-status").onchange = e => { state.status = e.target.value; drawMatrix(); };
$("f-group").onchange = e => { state.group = e.target.value; drawMatrix(); };
$("f-multi").onchange = e => { state.multi = !!e.target.value; if (state.status && !D.claims.some(c => st(c) === state.status)) { state.status = ""; $("f-status").value = ""; } drawMatrix(); };
$("f-q").oninput = e => { state.q = e.target.value; drawMatrix(); };
$("about").onclick = () => { state.hide = false; if (location.hash.length > 1) go(""); else route(); };
addEventListener("hashchange", route);
addEventListener("keydown", e => { if (e.key === "Escape" && location.hash.length > 1) go(""); });
document.querySelector(".wrap").addEventListener("scroll", untip);
new ResizeObserver(fit).observe(document.querySelector(".wrap"));
drawMatrix(); route();
</script>
__KEEP_QUERY__
</body>
</html>
"""

if __name__ == "__main__":
    build()
