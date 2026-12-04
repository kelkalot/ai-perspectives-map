"""
camp_style.py — one place for how a camp, a stance and a claim status are drawn, shared by build_graph.py,
build_claims_graph.py and build_explorer.py.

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


# ---- stances and claim status: shared by the matrix, the claims graph and the explorer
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


# ---------------------------------------------------------------- shared by the HTML pages
# A private Hugging Face Space serves a file only when the address carries the Space's signature as a query
# string. These two pieces pass that query string on: to the other pages when a link is clicked, and to the
# vendored script when the plain request for it was refused. Opened from disk or from a public site there is
# no query string and they do nothing.
KEEP_QUERY = ("<script>document.addEventListener('click',e=>{const a=e.target.closest?e.target.closest('a[href]'):null;"
              "if(a&&location.search&&!a.search&&!/^([a-z]+:|#)/i.test(a.getAttribute('href')))a.search=location.search;});</script>")
VIS_RETRY = ("<script>if(!window.vis&&location.search)document.write(\"<script src='vendor/vis-network.min.js\"+location.search+\"'><\\/script>\")</script>")
