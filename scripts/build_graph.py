"""
build_graph.py — render the connection graph from data/core.csv + data/edges.csv.

Outputs (in graph/), two variants per run:
  connections.{html,png,graphml}               organizations, people and documents
  connections_orgs_people.{html,png,graphml}   the same without documents (less cluttered)

  .html     interactive (vis-network, loaded from graph/vendor/, works offline)
  .png      static overview: one cluster per camp on a ring, unaffiliated entities in the middle
  .graphml  for Gephi / Cytoscape / networkx

Usage:
  python scripts/build_graph.py                                   # both variants
  python scripts/build_graph.py --relations funds,co_authored     # only these relations (both variants)
"""
import csv, json, math, os, re, sys
import networkx as nx
from camp_style import camp_style, face_edge, vis_color, swatch_html, NEUTRAL, INK, INK_SOFT, KEEP_QUERY, VIS_RETRY

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "graph")
os.makedirs(OUT, exist_ok=True)

SHAPES = {"camp": "star", "org": "box", "person": "dot", "document": "diamond", "claim": "triangle"}
STANCE_RELS = ("supports", "disputes", "qualifies", "evidences")   # drawn by build_claims_graph.py



CJK = r"[\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef]"
def latin_label(name):
    """Label for the static picture, whose font has no Chinese glyphs: '薛澜' in 'Xue Lan (薛澜)' is dropped, and a
    Chinese title followed by its English form in brackets is shown by the English form. The interactive page shows the full name."""
    if re.match(CJK, name):
        m = re.search(r"\(([^()]*[A-Za-z][^()]*)\)", name)
        if m: name = m.group(1)
    name = re.sub(r"\s*\([^()]*" + CJK + r"[^()]*\)", "", name)
    return re.sub(r"\s+", " ", re.sub(CJK + r"+", "", name)).strip(" ,;")

def load(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#39;")


def render(stem, include_papers, rel_filter, core, edges, camps, path_of):
    G = nx.DiGraph()
    for r in core.values():
        if r["type"] in ("claim", "camp"):
            continue  # claims are drawn by build_claims_graph.py; camps are shown as clusters and colours, not nodes
        if r["type"] == "document" and not include_papers:
            continue
        G.add_node(r["id"], label=r["name"], type=r["type"], camp=r["camp_id"],
                   camp_name=camps.get(r["camp_id"], "unaffiliated"), url=r["url"], confidence=r["confidence"])
    for e in edges:
        if e["source_id"] in G and e["target_id"] in G:
            if rel_filter and e["relation"] not in rel_filter:
                continue
            if e["relation"] in STANCE_RELS:
                continue
            G.add_edge(e["source_id"], e["target_id"], relation=e["relation"], note=e["note"], confidence=e["confidence"])
    # drop isolated nodes that belong to no camp; a camp member stays, so a camp whose members have no links yet still shows
    G.remove_nodes_from([n for n in G if G.degree(n) == 0 and not G.nodes[n]["camp"]])
    nx.write_graphml(G, os.path.join(OUT, f"{stem}.graphml"))

    # ---------------- interactive HTML
    nodes, links = [], []
    for n, d in G.nodes(data=True):
        deg = G.degree(n)
        career_html = ("<br><br><u>Career path</u><br>" + "<br>".join(path_of[n])) if n in path_of else ""
        color, border = vis_color(d["camp"])
        camp_line = f"{d['camp']} {d['camp_name']}" if d["camp"] else "no camp"
        nodes.append({
            "id": n, "label": d["label"] if d["type"] != "document" else d["label"][:40] + ("…" if len(d["label"]) > 40 else ""),
            "ntype": d["type"], "camp": d["camp"] or "none",
            "title": f"<b>{esc(d['label'])}</b><br>{d['type']} · {esc(camp_line)}<br>confidence: {d['confidence']}" + (f"<br><a href='{esc(d['url'])}' target='_blank'>source</a>" if d["url"] else "") + career_html,
            "shape": SHAPES[d["type"]],
            "size": 10 + 3 * min(deg, 14) if d["type"] != "document" else 8,
            "color": color, "borderWidth": border,
            "font": {"size": 14 if d["type"] == "org" else 11, "color": INK},
        })
    for s, t, d in G.edges(data=True):
        dashed = d["confidence"] != "verified"
        former = d["relation"] == "formerly_at"
        links.append({"from": s, "to": t, "label": "formerly" if former else d["relation"].replace("_", " "),
                      "title": esc(d["note"] or d["relation"]) + ("" if d["confidence"] == "verified" else " (unverified)"), "arrows": "to",
                      "dashes": True if former else dashed, "rel": d["relation"], "font": {"size": 9, "align": "middle", "color": "#b35c00" if former else "#555"},
                      "color": {"color": "#e07b00" if former else "#7a7a7a", "opacity": 0.55 if former else 0.6}, "width": 1.5 if former else 1})
    used = [c for c in camps if any(d["camp"] == c for _, d in G.nodes(data=True))]
    legend = "".join(swatch_html(c, f"{c} {esc(camps[c])}") for c in used) + swatch_html("", "no camp")
    options = "<option value=''>all camps</option>" + "".join(f"<option value='{c}'>{c} {esc(camps[c])}</option>" for c in used) + "<option value='none'>no camp</option>"
    docs_toggle = "<label style='margin-left:8px'><input type='checkbox' id='tDocs' checked> show documents</label>" if include_papers else "<input type='checkbox' id='tDocs' checked hidden>"
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>AI perspectives: connection graph</title>
<script src='vendor/vis-network.min.js'></script>{VIS_RETRY}{KEEP_QUERY}
<style>body{{font-family:system-ui,sans-serif;margin:0;color:{INK}}}#net{{width:100vw;height:82vh;border-top:1px solid #ddd}}#bar{{padding:8px 12px;font-size:13px;line-height:1.7}}#q{{width:220px}}#legend{{font-size:12px;color:{INK}}}.hint{{color:{INK_SOFT}}}</style></head>
<body><div id='bar'><a href='index.html'>Claims × camps table</a> · <b>Connections</b> — {G.number_of_nodes()} nodes, {G.number_of_edges()} edges. Solid edge = verified source; dashed = from memory, verify. Shapes: box org · dot person · diamond document. Colour and fill (solid / outlined / tinted) = camp; hover a node for its camp by name.
<br><span id='legend'>{legend}</span>
<br><input id='q' placeholder='find node…'> <label style='margin-left:8px'>camp <select id='camp'>{options}</select></label>
<label style='margin-left:12px'><input type='checkbox' id='tFormer' checked> show "formerly at" (orange dashed)</label>
{docs_toggle}
<label style='margin-left:8px'><input type='checkbox' id='tOnlyCareer'> career edges only</label>
<span class='hint' style='margin-left:12px'>click a node to highlight its connections · double-click opens its source · choosing a camp shows its members and their direct links</span></div><div id='net'></div>
<script>
const nodes=new vis.DataSet({json.dumps(nodes)});const edges=new vis.DataSet({json.dumps(links)});
const net=new vis.Network(document.getElementById('net'),{{nodes,edges}},{{physics:{{solver:'forceAtlas2Based',forceAtlas2Based:{{gravitationalConstant:-60,springLength:120}},stabilization:{{iterations:300}}}},interaction:{{hover:true,tooltipDelay:100}},edges:{{smooth:{{type:'continuous'}}}}}});
net.on('doubleClick',p=>{{if(p.nodes.length){{const n=nodes.get(p.nodes[0]);const m=n.title.match(/href='([^']+)'/);if(m)window.open(m[1],'_blank');}}}});
const allNodes=nodes.get(),allEdges=edges.get();
function refilter(){{const f=document.getElementById('tFormer').checked,dd=document.getElementById('tDocs').checked,oc=document.getElementById('tOnlyCareer').checked,cp=document.getElementById('camp').value;
 let keepN=new Set(allNodes.filter(n=>dd||n.ntype!=='document').map(n=>n.id));
 let keepE=allEdges.filter(e=>keepN.has(e.from)&&keepN.has(e.to)&&(f||e.rel!=='formerly_at')&&(!oc||e.rel==='formerly_at'||e.rel==='works_at'));
 if(cp){{const inCamp=new Set(allNodes.filter(n=>n.camp===cp&&keepN.has(n.id)).map(n=>n.id));
  keepE=keepE.filter(e=>inCamp.has(e.from)||inCamp.has(e.to));const near=new Set(inCamp);keepE.forEach(e=>{{near.add(e.from);near.add(e.to);}});keepN=near;}}
 nodes.clear();nodes.add(allNodes.filter(n=>keepN.has(n.id)));edges.clear();edges.add(keepE);}}
['tFormer','tDocs','tOnlyCareer','camp'].forEach(id=>document.getElementById(id).addEventListener('change',refilter));
net.on('click',p=>{{if(!p.nodes.length){{nodes.update(nodes.get().map(n=>({{id:n.id,opacity:1}})));edges.update(edges.get().map(e=>({{id:e.id,color:{{...e.color,opacity:e.rel==='formerly_at'?0.55:0.6}}}})));return;}}
 const sel=p.nodes[0];const nb=new Set(net.getConnectedNodes(sel));nb.add(sel);
 nodes.update(nodes.get().map(n=>({{id:n.id,opacity:nb.has(n.id)?1:0.12}})));
 edges.update(edges.get().map(e=>({{id:e.id,color:{{...e.color,opacity:(e.from===sel||e.to===sel)?1:0.05}}}})));}});
document.getElementById('q').addEventListener('change',e=>{{const v=e.target.value.toLowerCase();const hit=nodes.get().find(n=>n.label.toLowerCase().includes(v));if(hit){{net.focus(hit.id,{{scale:1.4,animation:true}});net.selectNodes([hit.id]);}}}});
</script></body></html>"""
    with open(os.path.join(OUT, f"{stem}.html"), "w", encoding="utf-8") as f:
        f.write(html)

    # ---------------- static PNG
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    H = G.to_undirected()
    # Camp-clustered layout (kept on purpose): each camp is a cluster on a ring; entities with no camp sit in the middle.
    # The ring grows with the number of camps so clusters never overlap, and each cluster grows with its membership.
    camp_ids = [c for c in camps if any(d["camp"] == c for _, d in H.nodes(data=True))]
    members = {c: [n for n, d in H.nodes(data=True) if d["camp"] == c] for c in camp_ids + [""]}

    def rings(c):
        ms = members[c]
        orgs_ = sorted([n for n in ms if H.nodes[n]["type"] == "org"], key=lambda n: -H.degree(n))
        ppl_ = sorted([n for n in ms if H.nodes[n]["type"] == "person"], key=lambda n: -H.degree(n))
        docs_ = [n for n in ms if H.nodes[n]["type"] == "document"]
        out, r = [], 0.0
        for items, arc in ((orgs_, 2.3), (ppl_, 1.45), (docs_, 1.25)):
            if not items:
                continue
            # a ring must be long enough to hold its labels: `arc` units of circumference per node
            r = max(r + 1.2, len(items) * arc / (2 * math.pi), 1.1)
            out.append((r, items))
        return out, (r + 0.9 if out else 1.5)

    layout = {c: rings(c) for c in camp_ids + [""]}
    rmax = max([layout[c][1] for c in camp_ids] or [3.4])
    n = max(len(camp_ids), 1)
    R = max(layout[""][1] + rmax + 0.8, (rmax + 0.5) / math.sin(math.pi / n) if n > 1 else 0.0)
    centers = {c: (R * math.cos(math.pi / 2 - 2 * math.pi * i / n), R * math.sin(math.pi / 2 - 2 * math.pi * i / n)) for i, c in enumerate(camp_ids)}
    centers[""] = (0.0, 0.0)
    pos = {}
    for c, (cx, cy) in centers.items():
        for k, (r, items) in enumerate(layout[c][0]):
            for j, node in enumerate(items):
                a = 2 * math.pi * j / len(items) + 0.35 * k
                pos[node] = (cx + r * math.cos(a), cy + r * math.sin(a))
    lim = R + rmax + 1.6
    side = min(max(20.0, lim * 1.15), 60.0)
    fig, ax = plt.subplots(figsize=(side, side), dpi=80)
    for c in camp_ids:
        cx, cy = centers[c]; hue, fill = camp_style(c); rad = layout[c][1]
        if fill == "solid":        # pale disc
            ax.add_patch(plt.Circle((cx, cy), rad, facecolor=hue, edgecolor=hue, alpha=0.07, linewidth=0, zorder=0))
        elif fill == "outlined":   # dashed ring, white inside
            ax.add_patch(plt.Circle((cx, cy), rad, facecolor="none", edgecolor=hue, alpha=0.9, linewidth=1.6, linestyle=(0, (5, 4)), zorder=0))
        else:                      # tinted: pale disc with a dotted ring
            ax.add_patch(plt.Circle((cx, cy), rad, facecolor=hue, edgecolor="none", alpha=0.07, linewidth=0, zorder=0))
            ax.add_patch(plt.Circle((cx, cy), rad, facecolor="none", edgecolor=hue, alpha=0.9, linewidth=1.8, linestyle=(0, (1, 3)), zorder=0))
        ax.text(cx, cy + rad + 0.25, f"{c}: {camps[c]}", ha="center", va="bottom", fontsize=13, fontweight="bold", color=INK)
    if members[""]:
        ax.text(0, layout[""][1] - 0.3, "no camp", ha="center", va="bottom", fontsize=11, color=INK_SOFT)
    solid = [(u, v) for u, v, d in H.edges(data=True) if d.get("confidence") == "verified"]
    dashed = [(u, v) for u, v, d in H.edges(data=True) if d.get("confidence") != "verified"]
    nx.draw_networkx_edges(H, pos, edgelist=solid, alpha=0.28, width=0.8, edge_color="#555555", ax=ax)
    nx.draw_networkx_edges(H, pos, edgelist=dashed, alpha=0.25, width=0.7, style="dashed", edge_color="#555555", ax=ax)
    for t, marker in (("org", "s"), ("person", "o"), ("document", "D")):
        ns = [node for node, d in H.nodes(data=True) if d["type"] == t]
        if not ns:
            continue
        fe = [face_edge(H.nodes[node]["camp"]) for node in ns]
        nx.draw_networkx_nodes(H, pos, nodelist=ns, node_shape=marker, node_color=[x[0] for x in fe], edgecolors=[x[1] for x in fe],
                               linewidths=[x[2] for x in fe],
                               node_size=[110 + 45 * min(H.degree(node), 14) if t != "document" else 60 for node in ns], ax=ax)
    for node, (x, y) in pos.items():
        t = H.nodes[node]["type"]; label = latin_label(H.nodes[node]["label"])
        short = label if len(label) <= 26 else label[:24] + "…"
        ax.text(x, y - (0.24 if t != "document" else 0.17), short, ha="center", va="top",
                fontsize=7.5 if t != "document" else 6, color=INK if t != "document" else INK_SOFT, zorder=5)
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
    handles = []
    for c in camp_ids:
        face, edge, lw = face_edge(c)
        handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=face, markeredgecolor=edge, markeredgewidth=max(lw, 1.2), markersize=10, label=f"{c} {camps[c]}"))
    handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=NEUTRAL, markersize=10, label="no camp"))
    handles += [Line2D([0], [0], marker="s", color="w", markerfacecolor="#bbbbbb", markersize=9, label="organization"),
                Line2D([0], [0], marker="o", color="w", markerfacecolor="#bbbbbb", markersize=9, label="person")]
    if include_papers:
        handles.append(Line2D([0], [0], marker="D", color="w", markerfacecolor="#bbbbbb", markersize=8, label="document"))
    handles += [Line2D([0], [0], color="#555555", lw=1, label="verified link"), Line2D([0], [0], color="#555555", lw=1, ls="--", label="from memory (verify)")]
    ax.legend(handles=handles, loc="lower left", fontsize=9, frameon=True, labelcolor=INK)
    ax.set_title("Perspectives on AI development: who is connected to whom", fontsize=14, color=INK)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{stem}.png"))
    plt.close(fig)
    print(f"{stem}: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges -> graph/{stem}.{{html,png,graphml}}")


def main():
    args = sys.argv[1:]
    rel_filter = set(args[args.index("--relations") + 1].split(",")) if "--relations" in args else None
    core = {r["id"]: r for r in load("core.csv")}
    edges = load("edges.csv")
    camps = {r["id"]: r["name"] for r in load("camps.csv")}
    careers = load("careers.csv") if os.path.exists(os.path.join(DATA, "careers.csv")) else []
    path_of = {}
    for c in careers:
        span = f" {c['start']}–{c['end']}" if (c["start"] or c["end"]) else ""
        tag = "now" if c["kind"] == "current" else "formerly"
        path_of.setdefault(c["person_id"], []).append(f"<b>{tag}</b> {esc(core.get(c['org_id'], {}).get('name', c['org_id']))}{span}" + (f" — {esc(c['role'])}" if c["role"] else "") + ("" if c["confidence"] == "verified" else " <i>(unverified)</i>"))
    render("connections", True, rel_filter, core, edges, camps, path_of)
    render("connections_orgs_people", False, rel_filter, core, edges, camps, path_of)


if __name__ == "__main__":
    main()
