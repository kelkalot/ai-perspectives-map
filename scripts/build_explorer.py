"""
build_explorer.py — the claims x camps matrix as one interactive page.

Reads data/*.csv and the notes in data/extracts/ (read-only). Writes graph/index.html: a single file with
its data, styles and script inside, so it opens from disk, needs no server and loads nothing from the network.

What the page shows:
  matrix    a table, claims in rows and camps in columns; a cell is the camp's stance, with the same colours
            and scope marks as agreement_matrix.png; rows can be filtered by topic, status and text
  a cell    the note, the quote and its source, every document cited for the position with the verdict of
            its check, and the other documents that were read against the same claim for that camp
  a claim   its status and every camp's position on it
  a camp    its core claim, its organizations and its positions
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
SCOPE_GLOSS = {"camp": "documents from several members state it",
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


def build():
    claims, positions, camps = load("claims.csv"), load("positions.csv"), load("camps.csv")
    papers, orgs, people, core = load("papers.csv"), load("orgs.csv"), load("people.csv"), load("core.csv")
    checks, findings = load("position_checks.csv"), load("key_findings.csv")
    camp_ids = [c["id"] for c in camps]
    pos = {(p["claim_id"], p["camp_id"]): p for p in positions}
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
        "status_order": [s for s in STATUS_ORDER if any(c["status"] == s for c in claims)],
        "status_gloss": STATUS_GLOSS, "scope_mark": SCOPE_MARK, "scope_gloss": SCOPE_GLOSS, "verdict_gloss": VERDICT_GLOSS,
        "camps": [{"id": c["id"], "name": c["name"], "core": c["core_claim"], "origin": c["origin"], "sw": swatch(c["id"]),
                   "orgs": [{"n": o["name"], "t": o["type"]} for o in orgs if o["camp_id"] == c["id"]],
                   "n_people": sum(p["camp_id"] == c["id"] for p in people),
                   "n_docs": sum(p["camp_id"] == c["id"] for p in papers)} for c in camps],
        "claims": [{"id": c["id"], "topic": c["topic"], "claim": c["claim"], "status": c["status"]} for c in sorted(claims, key=rank)],
        "positions": [{"k": p["claim_id"], "c": p["camp_id"], "s": p["stance"], "scope": p["scope"] or "camp", "note": p["note"],
                       "q": p["quote"], "qd": p["quote_doc"], "loc": p["locator"], "conf": p["confidence"],
                       "docs": [d for d in p["evidence_doc_ids"].split(";") if d]} for p in positions],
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
td .cell:hover, td .cell:focus-visible { outline: 2px solid var(--ink); outline-offset: -1px; }
td .cell.sel { outline: 3px solid var(--ink); outline-offset: -1px; }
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
body.compact td .cell { flex-direction: row; align-items: center; justify-content: center; min-height: 30px; padding: 2px 0; font-size: 12.5px; font-weight: 600; }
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
    <label>Search <input id="f-q" type="search" placeholder="words in the claim"></label>
    <label>Group rows by <select id="f-group"><option value="status">status</option><option value="topic">topic</option></select></label>
    <span id="count" class="muted"></span>
    <span style="flex:1"></span>
    <button class="lnk" id="about">How to read this</button>
    <a href="connections.html">Network of organizations, people and documents</a>
    <a href="claims_graph.html">Claims graph</a>
    <a id="repo" href="#" target="_blank" rel="noopener noreferrer">Data and methods</a>
  </div>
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
const state = { topic: "", status: "", q: "", group: "status", hide: true };   // "How to read this" opens the help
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
const tally = k => { const s = D.camps.map(c => pos[k + "/" + c.id]).filter(Boolean).map(p => p.s);
  return ["supports", "qualifies", "disputes"].map(w => [s.filter(x => x === w).length, w]).filter(x => x[0]).map(x => x[0] + " " + x[1]).join(", "); };
const swatch = c => h("span", { class: "sw", style: `background:${c.sw.bg};border:${c.sw.fill === "solid" ? "1px solid " : c.sw.fill === "outlined" ? "3px solid " : "3px dotted "}${c.sw.hue}` });
const stanceTag = s => h("span", { class: "stance", style: `border-color:${D.stance[s].edge};background:${D.stance[s].bg}` }, s);
const scopeText = p => p.scope === "camp" ? null : h("span", { class: "tag", title: D.scope_gloss[p.scope] }, D.scope_mark[p.scope]);

/* ---------- the matrix ---------- */
function rows() {
  const q = state.q.trim().toLowerCase();
  let r = D.claims.filter(c => (!state.topic || c.topic === state.topic) && (!state.status || c.status === state.status)
    && (!q || (c.id + " " + c.claim + " " + c.topic).toLowerCase().includes(q)));
  if (state.group === "topic") r = r.slice().sort((a, b) => a.topic.localeCompare(b.topic) || a.id.localeCompare(b.id));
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
  for (const c of list) {
    const g = c[state.group];
    if (g !== prev) {
      const n = list.filter(x => x[state.group] === g).length;
      body.append(h("tr", { class: "group" }, h("th", { colspan: D.camps.length + 1, scope: "colgroup" }, h("div", {},
        h("b", {}, g), state.group === "status" ? ": " + D.status_gloss[g] : "", ` (${n} claim${n === 1 ? "" : "s"})`))));
      prev = g;
    }
    const tr = h("tr", { "data-claim": c.id }, h("th", { class: "claim", scope: "row" }, h("button", { onclick: () => go(c.id) },
      h("span", { class: "id" }, c.id), c.claim,
      h("span", { class: "meta" }, (state.group === "status" ? c.topic : c.status) + " · " + tally(c.id)))));
    for (const cp of D.camps) {
      const p = pos[c.id + "/" + cp.id];
      if (!p) { tr.append(h("td", { class: "none" }, h("div", { role: "img", "aria-label": cp.id + ": no stated position" }))); continue; }
      const b = h("button", { class: "cell", "data-key": c.id + "/" + cp.id, style: `border-color:${D.stance[p.s].edge};background:${D.stance[p.s].bg}`,
        "aria-label": `${c.id}, ${cp.id} ${cp.name}: ${p.s}${p.scope === "camp" ? "" : ", " + D.scope_mark[p.scope]}`,
        onclick: () => go(c.id + "/" + cp.id) }, h("span", { class: "w" }, p.s), p.scope === "camp" ? null : h("i", { class: "w" }, D.scope_mark[p.scope]),
        h("span", { class: "l", "aria-hidden": "true" }, LETTER[p.s], p.scope === "camp" ? null : h("span", { class: "mk" }, SYMBOL[p.scope])));
      b.addEventListener("mouseenter", () => tip(b, cp, p)); b.addEventListener("focus", () => tip(b, cp, p));
      b.addEventListener("mouseleave", untip); b.addEventListener("blur", untip);
      tr.append(h("td", {}, b));
    }
    body.append(tr);
  }
  if (!list.length) body.append(h("tr", {}, h("th", { class: "claim", colspan: D.camps.length + 1 }, h("button", {}, "No claim matches these filters."))));
  t.append(body);
  $("count").textContent = `${list.length} of ${D.claims.length} claims`;
  fit(); mark();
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
  t.replaceChildren(h("b", {}, `${cp.id} ${cp.name}: ${p.s}` + (p.scope === "camp" ? "" : ` (${D.scope_mark[p.scope]})`)), note, h("span", {}, "  Click for the quote."));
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
function quoteBlock(q, docId, loc) {
  const d = D.docs[docId];
  return h("blockquote", {}, "“" + q + "”", h("footer", {}, d ? [link(d.t, docId), ` (${d.y})`] : docId, loc ? ", " + loc : "",
    d && d.url ? [" · ", h("a", { href: d.url, target: "_blank", rel: "noopener noreferrer" }, "source")] : null));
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
  out.push(h("h3", {}, "The camp's position"), h("p", {}, rich(p.note)));
  if (p.q) out.push(quoteBlock(p.q, p.qd, p.loc));
  out.push(h("p", { class: "muted" }, p.conf === "verified" ? "The quote was found by a script in the archived text of its source. Whether it amounts to “" + p.s + "” is an AI agent's reading."
    : "This position has not been checked against the text of its source."));
  const all = checks[k + "/" + c] || []; const cited = new Set(p.docs);
  out.push(h("h3", {}, `Documents cited for this position (${p.docs.length})`));
  for (const d of p.docs) {
    const mine = all.filter(x => x.d === d);
    out.push(h("div", { class: "item" }, h("div", {}, docLine(d), d === p.qd ? h("span", { class: "muted" }, "  · source of the quote above") : null),
      mine.length ? mine.map(x => checkItem(x, false, d === p.qd ? p.q : null)) : (d === p.qd ? null : h("p", { class: "muted" }, D.docs[d] && !D.docs[d].archived ? "Not archived (a book or a page that could not be fetched), so no check." : "No separate check recorded."))));
  }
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
  const ps = D.camps.map(c => pos[k + "/" + c.id]).filter(Boolean);
  out.push(h("p", { class: "muted" }, `${ps.length} of ${D.camps.length} camps have a stated position: ${tally(k)}. A camp that is not listed has no document that states one.`));
  for (const w of ["supports", "qualifies", "disputes"]) {
    const g = ps.filter(p => p.s === w); if (!g.length) continue;
    out.push(h("h3", {}, `${w} (${g.length})`));
    for (const p of g) out.push(h("div", { class: "item" }, h("div", {}, link(p.c + " " + camp[p.c].name, k + "/" + p.c), " ", scopeText(p)), h("p", {}, rich(p.note))));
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
  if (d.f.length) { out.push(h("h3", {}, `Key findings (${d.f.length})`));
    for (const f of d.f) out.push(h("div", { class: "item" }, h("p", {}, f.f), f.q ? h("blockquote", {}, "“" + f.q + "”", f.l ? h("footer", {}, f.l) : null) : null)); }
  return out;
}
function viewAbout() {
  const m = D.meta;
  return [h("h2", {}, "How to read this"),
    h("p", {}, "Each row is a claim about AI. Each column is a camp: organizations and people who argue from similar premises. A coloured cell says that documents published by the camp's members support, qualify or dispute the claim. An empty cell means no document states a position. It does not mean the camp has no view."),
    h("p", {}, "Click a cell for the note, the quote and its source. Click a claim or a camp for its overview."),
    h("h3", {}, "How it was made"),
    h("p", {}, `The map started from a seed written by a person: a list of camps with their definitions, rules for the agents and examples of how to extract information from a document. AI agents (Claude Code with Claude Opus subagents) extended it under that person's direction: they added further camps, and the organizations, people, documents, claims and positions. They read ${m.n_docs_read} archived documents and chose the quotes. A script checks that every quote is in the archived text of its source.`),
    h("p", {}, "The script cannot check meaning. Whether a quote amounts to “supports” or “disputes”, and which camp an organization belongs to, is an agent's reading. A person reviewed the data and did not audit it row by row."),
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
  h("span", {}, "The square beside a camp's ID is its mark in the network views."));
$("f-topic").onchange = e => { state.topic = e.target.value; drawMatrix(); };
$("f-status").onchange = e => { state.status = e.target.value; drawMatrix(); };
$("f-group").onchange = e => { state.group = e.target.value; drawMatrix(); };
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
