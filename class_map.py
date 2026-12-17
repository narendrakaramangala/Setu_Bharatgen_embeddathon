"""The t-SNE map of topics.py, coloured by class (5 to 10), and how often the nearest problem is from the same class.

Uses the map positions saved in eval/topic_map.html, so both maps have the same layout, and the cached vectors: no
API calls. Run topics.py first. Writes eval/classes.md and eval/class_map.html; neither contains textbook problems.
"""
import json
import re
from html import escape

import numpy as np
import pandas as pd

from embed import embed
from topics import ROOT, md_table, nearest_topic

CLASSES = range(5, 11)
# one blue, light to dark: an ordered scale for an ordered label (steps 250-700 of the default ramp)
SHADE = dict(zip(CLASSES, ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]))
W, M = 1000, 16


def svg_points(points, height, colour, on=None, order=None, big=1.0, label=""):
    """One map. on=None colours every problem; else problems where on(p) is true are coloured and the rest grey.
    colour(p) gives a problem's colour; order (one number per problem) fixes which dot is drawn on top."""
    h = round(height * (W - 2 * M) + 2 * M)
    rank = order if order is not None else range(len(points))
    lit = (lambda p: True) if on is None else on
    rows = [p for _, p in sorted(zip(rank, points), key=lambda r: (lit(r[1]), r[1]["l"] == "kn", r[0]))]
    out = [f'<svg viewBox="0 0 {W} {h}" role="img" aria-label="{escape(label)}">']
    for p in rows:
        x, y = M + p["x"] * (W - 2 * M), h - M - p["y"] * (W - 2 * M)
        if not lit(p):
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#d4d4d4"/>')
        elif p["l"] == "en":
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{8.5 * big:.1f}" fill="none" stroke="{colour(p)}" stroke-width="2.5"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 * big:.1f}" fill="{colour(p)}" stroke="#fff" stroke-width="1"/>')
    return "\n".join(out + ["</svg>"])


def svg(points, height, on=None, big=1.0, label=""):
    """The map by class. on=None colours every problem by class; on=k shows class k and greys the rest."""
    return svg_points(points, height, lambda p: SHADE[p["k"]], None if on is None else (lambda p: p["k"] == on),
                      [p["o"] for p in points], big, label)


def main():
    page = (ROOT / "eval" / "topic_map.html").read_text()
    data = json.loads(re.search(r"const D=(\{.*?\});\n", page, re.S).group(1))
    df = pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"})
    if len(df) != len(data["points"]):
        raise SystemExit("eval/topic_map.html is out of date: run topics.py first.")
    order = np.random.default_rng(0).permutation(len(df))  # drawing order, so no class always sits on top
    points = [p | {"o": int(o)} for p, o in zip(data["points"], order)]

    vecs = embed(df["text"].tolist())
    sim, cls = vecs @ vecs.T, df["class"].to_numpy()
    pairs = df["pair_id"].fillna(-1).astype(int).to_numpy()
    en, kn = (df["lang"] == "en").to_numpy(), (df["lang"] == "kn").to_numpy()
    pct = lambda v: f"{v:.0%}"
    tests = []
    for name, q, c in [("Any problem → nearest of all problems", en | kn, en | kn), ("English → nearest Kannada", en, kn),
                       ("Kannada → nearest English", kn, en)]:
        hit, chance, _ = nearest_topic(sim, q, c, cls, pairs)
        tests.append([name, int(q.sum()), pct(hit), pct(chance)])

    # For Kannada problems of each class: the class of the nearest English problem (own translation not counted)
    e = np.flatnonzero(en)
    grid = []
    for k in CLASSES:
        q = np.flatnonzero(kn & (cls == k))
        s = sim[np.ix_(q, e)].copy()
        s[(pairs[q][:, None] == pairs[e]) & (pairs[q][:, None] >= 0)] = -np.inf
        near = cls[e][s.argmax(1)]
        grid.append([f"Class {k}", len(q), *(pct((near == j).mean()) for j in CLASSES)])
    head = ["Kannada problems", "Problems", *(f"Class {j}" for j in CLASSES)]
    count = [[f"Class {k}", int((kn & (cls == k)).sum()), int((en & (cls == k)).sum())] for k in CLASSES]

    (ROOT / "eval" / "classes.md").write_text("\n\n".join([
        "# Classes", "The same t-SNE map as the topic map, coloured by class. See class_map.html.",
        md_table(["Class", "Kannada problems", "English problems"], count),
        "## Is the nearest problem from the same class?",
        "Nearest neighbour by cosine similarity on the full vectors. A problem's own printed translation does not count.",
        md_table(["Test", "Problems", "Same class", "By chance"], tests),
        "## Which class is the nearest English problem from?",
        "Each row: the Kannada problems of one class, and the class of their nearest English problem.", md_table(head, grid)]) + "\n")

    key = "".join(f'<span><i style="background:{SHADE[k]}"></i>Class {k}</span>' for k in CLASSES)
    panels = "".join(
        f'<div class="panel" id="class{k}"><h3>Class {k}</h3><span>{int((kn & (cls == k)).sum())} Kannada, '
        f'{int((en & (cls == k)).sum())} English</span>{svg(points, data["height"], k, 2.2, f"Where Class {k} problems sit")}</div>'
        for k in CLASSES)
    (ROOT / "eval" / "class_map.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Setu: map of maths problems by class</title><style>
body{{margin:0;background:#fff;color:#191919;font:16px/1.5 system-ui,sans-serif}}main{{max-width:1080px;margin:0 auto;padding:24px 16px 48px}}
h1{{font-size:1.6rem;margin:0 0 4px}}h2{{font-size:1.2rem;margin:36px 0 4px}}h3{{font-size:.95rem;margin:0}}p{{max-width:70ch}}
.key{{display:flex;gap:20px;flex-wrap:wrap;margin:8px 0}}.key i{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px}}
.key i.ring{{background:none;border:2.5px solid #666;box-sizing:border-box}}svg{{display:block;width:100%;height:auto}}
#panels{{display:grid;grid-template-columns:repeat(3,1fr);gap:20px 16px}}.panel span{{color:#666;font-size:.85rem}}
.panel svg{{border:1px solid #e2e2e2;border-radius:6px;margin-top:4px}}
</style></head><body><main>
<h1>Map of maths problems by class</h1>
<p>The same t-SNE map as the topic map: each dot is one textbook problem, placed by <code>param2-embedding</code>. Darker blue is a higher class.</p>
<div class="key" id="key">{key}</div><div class="key"><span><i style="background:#666"></i>Kannada</span><span><i class="ring"></i>English</span></div>
<div id="main">{svg(points, data["height"], label="t-SNE map of all problems, coloured by class")}</div>
<h2>One panel per class</h2><p>The same map each time, with one class in blue and the rest in grey.</p>
<div id="panels">{panels}</div>
</main></body></html>
""")
    print((ROOT / "eval" / "classes.md").read_text())


if __name__ == "__main__":
    main()
