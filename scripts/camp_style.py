"""
camp_style.py — one place for how a camp is drawn, shared by build_graph.py and build_claims_graph.py.

Colour cannot tell seventeen groups apart on its own, so a camp's mark is a combination of two things:
  hue    one of eight fixed hues, in a fixed order that keeps neighbours distinguishable for colour-blind readers
  fill   solid for camps C1-C8, outlined (white inside, coloured ring) for C9-C16,
         tinted (pale inside, coloured dotted ring) for C17-C24
and every chart also names the camp in text (cluster title, node tooltip, legend). The style follows the
camp's ID, not its position in a list, so adding or filtering camps never repaints the others.
"""
HUES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
FILLS = ["solid", "outlined", "tinted"]
NEUTRAL = "#9e9e9e"      # no camp
INK = "#191919"          # text
INK_SOFT = "#666666"     # secondary text
SURFACE = "#ffffff"


def tint(hue, share=0.30):
    """the hue mixed with the white surface (share = how much hue is left)."""
    r, g, b = (int(hue[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(round(255 - (255 - v) * share) for v in (r, g, b))


def camp_style(camp_id):
    """returns (hue, fill) for a camp ID such as 'C7'; fill is 'solid', 'outlined' or 'tinted'. No camp: neutral, solid."""
    if not camp_id:
        return NEUTRAL, "solid"
    i = int(camp_id[1:]) - 1
    if i >= len(FILLS) * len(HUES):
        raise SystemExit(f"{camp_id}: more than {len(FILLS) * len(HUES)} camps; add another mark style in scripts/camp_style.py")
    return HUES[i % len(HUES)], FILLS[i // len(HUES)]


def face_edge(camp_id):
    """(face colour, edge colour, edge width) for matplotlib markers."""
    hue, fill = camp_style(camp_id)
    if fill == "outlined":
        return SURFACE, hue, 2.0
    if fill == "tinted":
        return tint(hue), hue, 2.0
    return hue, SURFACE, 0.6


def vis_color(camp_id):
    """node colour dict and border width for vis-network."""
    hue, fill = camp_style(camp_id)
    bg = {"solid": hue, "outlined": SURFACE, "tinted": tint(hue)}[fill]
    return {"background": bg, "border": hue, "highlight": {"background": bg, "border": INK}, "hover": {"background": bg, "border": INK}}, (1 if fill == "solid" else 3)


def swatch_html(camp_id, label):
    hue, fill = camp_style(camp_id)
    box = {"solid": f"background:{hue};border:1px solid {hue};width:12px;height:12px",
           "outlined": f"background:{SURFACE};border:3px solid {hue};width:8px;height:8px",
           "tinted": f"background:{tint(hue)};border:3px dotted {hue};width:8px;height:8px"}[fill]
    return (f"<span style='display:inline-block;margin:0 10px 2px 0;white-space:nowrap'>"
            f"<span style='display:inline-block;{box};border-radius:3px;margin-right:4px;vertical-align:-1px'></span>{label}</span>")
