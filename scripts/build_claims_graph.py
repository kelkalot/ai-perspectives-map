"""
build_claims_graph.py — where the camps agree and disagree.

Reads data/claims.csv, data/positions.csv, data/camps.csv, data/papers.csv (read-only: claim status is
computed by seed_claims.py). Outputs (graph/):
  agreement_matrix.png   claims x camps grid: blue supports, grey qualifies, red disputes, blank = no position;
                         a filled corner dot marks a position whose quote was found in the archived text
  claims_graph.png       bipartite graph: camps <-> claims, edge colour = stance, claim shade = status
  claims_graph.html      interactive version (vis-network); hover a claim for evidence, hover an edge for the quote
  claims_graph.graphml   for Gephi / Cytoscape
  findings_summary.md    the same as a markdown table plus per-claim detail with quotes
"""
import csv, json, os
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from camp_style import camp_style, face_edge, vis_color, INK, INK_SOFT, SURFACE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data"); OUT = os.path.join(ROOT, "graph"); os.makedirs(OUT, exist_ok=True)


def load(n):
    with open(os.path.join(DATA, n), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


claims = load("claims.csv"); positions = load("positions.csv"); camps = load("camps.csv"); papers = {p["id"]: p for p in load("papers.csv")}
camp_ids = [c["id"] for c in camps]; camp_names = {c["id"]: c["name"] for c in camps}
SCORE = {"supports": 1.0, "qualifies": 0.0, "disputes": -1.0}
# stance is a polarity: two opposed hues with a neutral grey midpoint; the word is always printed too
STANCE_COLOR = {"supports": "#257de0", "qualifies": "#9c9c9c", "disputes": "#ec4647"}
STANCE_CELL = {"supports": "#257de0", "qualifies": "#e4e4e4", "disputes": "#ec4647"}
STANCE_TEXT = {"supports": "white", "qualifies": INK, "disputes": "white"}
# status: one neutral ramp for how much the camps disagree (light = settled, dark = polarized). Whether a settled
# claim is accepted or rejected is carried by the word, which is always printed, and by the stance colours.
STATUS_ORDER = ["agreed", "mostly-agreed", "qualified", "mostly-rejected", "rejected", "leans-for", "leans-against", "contested", "polarized", "narrow", "single-camp"]
STATUS_COLOR = {"agreed": "#efefef", "rejected": "#efefef", "mostly-agreed": "#d2d2d2", "mostly-rejected": "#d2d2d2", "qualified": "#a8a8a8",
                "leans-for": "#7a7a7a", "leans-against": "#7a7a7a", "contested": "#555555", "polarized": "#191919", "narrow": SURFACE, "single-camp": SURFACE}
STATUS_TEXT = {"agreed": INK, "rejected": INK, "mostly-agreed": INK, "mostly-rejected": INK, "qualified": INK, "leans-for": "white", "leans-against": "white",
               "contested": "white", "polarized": "white", "narrow": INK_SOFT, "single-camp": INK_SOFT}
STATUS_GLOSS = {"agreed": "every camp with a position supports (four camps or more)", "mostly-agreed": "nobody disputes; supporters at least as many as qualifiers",
                "qualified": "most camps accept only part: qualifiers are the largest group with nobody opposite, or more than half of the camps even though both poles exist",
                "mostly-rejected": "nobody supports; disputers at least as many as qualifiers", "rejected": "every camp with a position disputes",
                "leans-for": "supports and disputes both occur; disputers are one camp or under half the supporters",
                "leans-against": "supports and disputes both occur; supporters are one camp or under half the disputers",
                "contested": "one camp supports and one disputes",
                "polarized": "supports and disputes both occur, two or more camps each, neither side more than double the other",
                "narrow": "two or three camps have a stated position and none opposes another: too few to call agreement",
                "single-camp": "fewer than two camps have a stated position"}
SCOPE_MARK = {"split": "camp split", "dissent": "with dissent", "single": "one source"}      # printed under the stance in the matrix
SCOPE_MD = {"split": "÷", "dissent": "†", "single": "¹"}                                      # suffix in the markdown table

pos = {(p["claim_id"], p["camp_id"]): p for p in positions}


def wrap(s_, n=24):
    out, line = [], ""
    for w_ in s_.split():
        if line and len(line) + len(w_) + 1 > n: out.append(line); line = w_
        else: line = (line + " " + w_).strip()
    return "\n".join(out + [line])


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tally(c):
    """'5S 2Q 1D': how many camps support, qualify and dispute the claim."""
    st = [pos[(c["id"], cp)]["stance"] for cp in camp_ids if (c["id"], cp) in pos]
    return " ".join(f"{st.count(k)}{k[0].upper()}" for k in ("supports", "qualifies", "disputes") if st.count(k))


# ---- order claims by status (settled first, polarized, narrow and single-camp last), then by how many camps take a position
def rank(c):
    n = sum((c["id"], cp) in pos for cp in camp_ids)
    return (STATUS_ORDER.index(c["status"]), -n, int(c["id"][1:]))
order = sorted(claims, key=rank)

# ---- matrix
ncl, ncp = len(order), len(camp_ids)
fig, ax = plt.subplots(figsize=(9.5 + 1.0 * ncp, 0.56 * ncl + 3.4), dpi=110)
ax.set_xlim(-0.5, ncp - 0.5); ax.set_ylim(ncl - 0.5, -0.5)
for i, c in enumerate(order):
    for j, cp in enumerate(camp_ids):
        if (c["id"], cp) not in pos:
            ax.add_patch(plt.Rectangle((j - 0.47, i - 0.44), 0.94, 0.88, facecolor="#fafafa", edgecolor="#e9e9e9", linewidth=0.6))
            continue
        p = pos[(c["id"], cp)]
        ax.add_patch(plt.Rectangle((j - 0.47, i - 0.44), 0.94, 0.88, facecolor=STANCE_CELL[p["stance"]], edgecolor="none"))
        mark = SCOPE_MARK.get(p.get("scope", ""))
        ax.text(j, i - (0.13 if mark else 0), p["stance"], ha="center", va="center", fontsize=7.5, color=STANCE_TEXT[p["stance"]], fontweight="bold")
        if mark:
            ax.text(j, i + 0.2, mark, ha="center", va="center", fontsize=6.2, color=STANCE_TEXT[p["stance"]], style="italic")
        if p.get("confidence") == "verified":
            ax.plot(j + 0.38, i - 0.31, marker="o", markersize=3.2, color=STANCE_TEXT[p["stance"]])
head = lambda name: wrap(name.replace("-", "- "), 13).replace("- ", "-")      # a long hyphenated word may break at its hyphen
ax.set_xticks(range(ncp)); ax.set_xticklabels([f"{c}\n{head(camp_names[c])}" for c in camp_ids], fontsize=7.5, color=INK)
ax.xaxis.tick_top()
ax.set_yticks(range(ncl))
ax.set_yticklabels([f"{c['id']}  {c['claim'][:92]}{'…' if len(c['claim']) > 92 else ''}   [{c['status']} · {tally(c)}]" for c in order], fontsize=8, color=INK)
prev = None
for i, c in enumerate(order):                      # a rule and a label where a new status group starts
    if c["status"] != prev:
        if i: ax.axhline(i - 0.5, color="#888888", linewidth=0.8, xmin=0, xmax=1)
        ax.text(ncp - 0.45, i - 0.36, wrap(f"{c['status']}: {STATUS_GLOSS[c['status']]}", 46), ha="left", va="top", fontsize=7.5, color=INK_SOFT, style="italic", clip_on=False)
        prev = c["status"]
ax.tick_params(length=0)
for sp in ax.spines.values(): sp.set_visible(False)
handles = [Line2D([0], [0], marker="s", color="w", markerfacecolor=STANCE_CELL[s], markeredgecolor="#cccccc", markersize=11, label=s) for s in STANCE_CELL]
handles += [Line2D([0], [0], marker="s", color="w", markerfacecolor="#fafafa", markeredgecolor="#e0e0e0", markersize=11, label="no stated position"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=INK, markersize=5, label="dot: quote found in the archived document"),
            Line2D([0], [0], marker="", color="w", label="'camp split': members disagree · 'with dissent': a named member dissents · 'one source': one organization or author team")]
ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=3, fontsize=8, frameon=False, labelcolor=INK)
ax.set_title("Where the camps agree and disagree\nrows grouped by status: settled claims at the top, polarized, narrow and single-camp claims at the bottom", fontsize=11, pad=16, color=INK, loc="left")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "agreement_matrix.png"), bbox_inches="tight", pad_inches=0.25); plt.close(fig)   # tight: keeps the group labels right of the matrix

# ---- bipartite graph
G = nx.Graph()
for c in camps:
    G.add_node(c["id"], kind="camp", label=f"{c['id']} {c['name']}")
for c in claims:
    G.add_node(c["id"], kind="claim", label=f"{c['id']} {c['claim']}", status=c["status"], topic=c["topic"])
for p in positions:
    G.add_edge(p["camp_id"], p["claim_id"], stance=p["stance"], note=p["note"], docs=p["evidence_doc_ids"], confidence=p.get("confidence", ""))
nx.write_graphml(G, os.path.join(OUT, "claims_graph.graphml"))

width = max(22.0, 1.25 * ncl)
fig, ax = plt.subplots(figsize=(width, 14), dpi=90)
P = {c["id"]: (i * 1.0, 0.0) for i, c in enumerate(order)}   # claims on a line ordered by polarization; camps above
for j, cp in enumerate(camp_ids):
    P[cp] = ((ncl - 1) * (j + 0.5) / ncp, 6.0)
for u, v, d in G.edges(data=True):
    ax.plot([P[u][0], P[v][0]], [P[u][1], P[v][1]], color=STANCE_COLOR[d["stance"]], alpha=0.5, lw=1.6 if d["stance"] != "qualifies" else 1.0, ls="-" if d["stance"] != "qualifies" else "--", zorder=1)
for cp in camp_ids:
    face, edge, lw = face_edge(cp)
    ax.scatter(*P[cp], s=900, color=face, zorder=3, edgecolors=edge, linewidths=max(lw, 1.5) * 1.6)
    ax.text(P[cp][0], P[cp][1] + 0.42, f"{cp}\n{wrap(camp_names[cp], 16)}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=INK)
for c in order:
    ax.scatter(*P[c["id"]], s=420, color=STATUS_COLOR[c["status"]], zorder=3, edgecolors="#666666", linewidths=0.8)
    ax.text(P[c["id"]][0], P[c["id"]][1] - 0.35, c["id"], ha="center", va="top", fontsize=8, fontweight="bold", color=INK)
    ax.text(P[c["id"]][0], P[c["id"]][1] - 0.75, wrap(c["claim"], 22), ha="center", va="top", fontsize=6.3, color=INK)
handles = [Line2D([0], [0], color=STANCE_COLOR[s], lw=2, ls="--" if s == "qualifies" else "-", label=f"edge: {s}") for s in STANCE_COLOR]
handles += [Line2D([0], [0], marker="o", color="w", markerfacecolor=STATUS_COLOR[s], markeredgecolor="#666666", markersize=11, label=f"claim: {s}") for s in STATUS_ORDER if any(c["status"] == s for c in claims)]
ax.legend(handles=handles, loc="upper left", fontsize=8, ncol=2, labelcolor=INK)
ax.set_xlim(-1, ncl); ax.set_ylim(-5.2, 8.2); ax.axis("off")
ax.set_title("Claims and stances — claims ordered left (settled) to right (polarized, then single-camp)", fontsize=12, color=INK)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "claims_graph.png")); plt.close(fig)

# ---- interactive
nodes, links = [], []
for c in camps:
    color, border = vis_color(c["id"])
    nodes.append({"id": c["id"], "label": f"{c['id']} {wrap(c['name'], 22)}", "shape": "dot", "size": 26, "color": color, "borderWidth": border + 1, "font": {"size": 14, "color": INK}, "title": esc(c["core_claim"])})
for c in claims:
    ev = sorted({d for p in positions if p["claim_id"] == c["id"] for d in p["evidence_doc_ids"].split(";") if d})
    evs = "<br>".join(f"• {esc(papers[d]['title'][:70])} ({papers[d]['year']})" if d in papers else d for d in ev)
    nodes.append({"id": c["id"], "label": c["id"] + " " + wrap(c["claim"], 30), "shape": "box", "color": {"background": STATUS_COLOR[c["status"]], "border": "#666666"}, "font": {"size": 10, "color": STATUS_TEXT[c["status"]]},
                  "title": f"<b>{esc(c['claim'])}</b><br>topic: {esc(c['topic'])} · status: {c['status']}<br><br>Evidence:<br>{evs}"})
for p in positions:
    quote = f"<br><i>“{esc(p['quote'][:400])}”</i><br>— {esc(papers[p['quote_doc']]['title'][:70]) if p.get('quote_doc') in papers else ''} {esc(p.get('locator', ''))}" if p.get("quote") else ""
    links.append({"from": p["camp_id"], "to": p["claim_id"], "color": {"color": STANCE_COLOR[p["stance"]], "opacity": 0.8}, "width": 3 if p["stance"] != "qualifies" else 1.5,
                  "dashes": p["stance"] == "qualifies", "title": f"{p['camp_id']} {p['stance']}: {esc(p['note'])} ({p.get('confidence', '')}){quote}"})
html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Claims and stances</title>
<script src='vendor/vis-network.min.js'></script>
<style>body{{font-family:system-ui,sans-serif;margin:0;color:{INK}}}#net{{width:100vw;height:90vh}}#bar{{padding:8px 12px;font-size:13px}}</style></head>
<body><div id='bar'><b>Claims and stances.</b> Circles = camps (colour and solid / outlined / tinted fill; hover for the camp's core claim); boxes = claims, shaded light (settled) to dark (polarized); white = only one camp has a position.
Edge: blue supports · grey dashed qualifies · red disputes. Hover a claim for its evidence documents, an edge for the note and the quoted passage.</div><div id='net'></div>
<script>const nodes=new vis.DataSet({json.dumps(nodes)});const edges=new vis.DataSet({json.dumps(links)});
new vis.Network(document.getElementById('net'),{{nodes,edges}},{{physics:{{solver:'forceAtlas2Based',forceAtlas2Based:{{gravitationalConstant:-80,springLength:160}},stabilization:{{iterations:400}}}},interaction:{{hover:true}}}});</script></body></html>"""
with open(os.path.join(OUT, "claims_graph.html"), "w", encoding="utf-8") as f:
    f.write(html)

# ---- markdown summary
nver = sum(p.get("confidence") == "verified" for p in positions)
lines = ["# Findings: where the camps agree and disagree", "",
         "Rows are grouped by status, settled claims first. Cells: S = supports, Q = qualifies, D = disputes, blank = no stated position; "
         "÷ = the camp is split (the note says who says what), † = the camp's main line with a named dissenter, ¹ = all evidence from one organization or author team.", "",
         "Status: " + "; ".join(f"**{k}** = {v}" for k, v in STATUS_GLOSS.items()) + ".", "",
         (f"All {len(positions)} positions are backed by a quote found in the archived document (marked ✓ below)." if nver == len(positions) else
          f"{nver} of {len(positions)} positions are backed by a quote found in the archived document (marked ✓ below); the other {len(positions) - nver} are readings that have not been checked against the text."), "",
         "| Camp | Name |", "|---|---|"] + [f"| {c['id']} | {c['name']} |" for c in camps] + ["",
         "| ID | Claim | Status | " + " | ".join(camp_ids) + " |", "|---|---|---|" + "---|" * len(camp_ids)]
for c in order:
    cells = [{"supports": "S", "qualifies": "Q", "disputes": "D"}[pos[(c["id"], cp)]["stance"]] + SCOPE_MD.get(pos[(c["id"], cp)].get("scope", ""), "") if (c["id"], cp) in pos else "" for cp in camp_ids]
    lines.append(f"| {c['id']} | {c['claim']} | {c['status']} ({tally(c)}) | " + " | ".join(cells) + " |")
lines += ["", "## Positions in detail", ""]
for c in order:
    lines.append(f"### {c['id']} — {c['claim']}  _({c['topic']}; {c['status']})_")
    for cp in camp_ids:
        if (c["id"], cp) in pos:
            p = pos[(c["id"], cp)]
            docs = ", ".join(papers[d]["title"] if d in papers else d for d in p["evidence_doc_ids"].split(";") if d)
            mark = " ✓" if p.get("confidence") == "verified" else ""
            scope = {"split": " (camp split)", "dissent": " (with dissent)", "single": " (one source)"}.get(p.get("scope", ""), "")
            lines.append(f"- **{cp} {camp_names[cp]}** — {p['stance']}{scope}{mark}: {p['note']}. _Evidence: {docs}_")
            if p.get("quote"):
                src = papers[p["quote_doc"]]["title"] if p.get("quote_doc") in papers else p.get("quote_doc", "")
                lines.append(f"  > “{p['quote']}” — {src}{(', ' + p['locator']) if p.get('locator') else ''}")
    lines.append("")
with open(os.path.join(OUT, "findings_summary.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("wrote graph/agreement_matrix.png, claims_graph.png, claims_graph.html, claims_graph.graphml, findings_summary.md")
