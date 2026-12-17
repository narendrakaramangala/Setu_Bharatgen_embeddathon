"""Do the param2-embedding vectors group by language or by meaning? Cached vectors only: no API calls.

Uses the map positions saved in eval/topic_map.html (run topics.py first), so the maps share one layout.
Writes eval/languages.md and eval/language_map.html; neither contains textbook problems.
"""
import json
import re

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score
from sklearn.model_selection import cross_val_score

from class_map import svg_points
from embed import embed
from topics import ROOT, md_table, with_topics

LANG = {"kn": ("Kannada", "#257de0"), "en": ("English", "#f47230")}


def main():
    page = (ROOT / "eval" / "topic_map.html").read_text()
    data = json.loads(re.search(r"const D=(\{.*?\});\n", page, re.S).group(1))
    df = with_topics(pd.read_csv(ROOT / "data" / "problems.csv", dtype={"pair_id": "Int64"}))
    if len(df) != len(data["points"]):
        raise SystemExit("eval/topic_map.html is out of date: run topics.py first.")
    vecs = np.asarray(embed(df["text"].tolist()))
    lang, topic = df["lang"].to_numpy(), df["topic"].to_numpy()
    pairs = df["pair_id"].fillna(-1).astype(int).to_numpy()
    sim = vecs @ vecs.T
    np.fill_diagonal(sim, -np.inf)
    twin = (pairs[:, None] == pairs[None, :]) & (pairs[:, None] >= 0)
    pct = lambda v: f"{v:.0%}"

    # 1. Neighbours
    no_twin = np.where(twin, -np.inf, sim)
    near, near_any = no_twin.argmax(1), sim.argmax(1)
    share_kn = (lang == "kn").mean()
    chance = share_kn ** 2 + (1 - share_kn) ** 2
    top10 = np.argsort(-no_twin, 1)[:, :10]
    paired = pairs >= 0
    neighbours = [
        ["Nearest neighbour is in the same language (own translation not counted)", pct((lang[near] == lang).mean()), pct(chance)],
        ["Of the 10 nearest, share in the same language (own translation not counted)", pct((lang[top10] == lang[:, None]).mean()), pct(chance)],
        ["Nearest neighbour is in the same language (translations allowed)", pct((lang[near_any] == lang).mean()), pct(chance)],
        [f"Paired problems ({paired.sum():,}): nearest neighbour is the problem's own translation",
         pct(twin[np.flatnonzero(paired), near_any[paired]].mean()), "–"]]

    # 2. Similarity: language against meaning
    iu = np.triu_indices(len(df), 1)
    same_lang, same_topic = (lang[:, None] == lang[None, :])[iu], (topic[:, None] == topic[None, :])[iu]
    s, t = sim[iu], twin[iu]
    mean = lambda m: f"{s[m].mean():.3f}"
    sims = [["Translation pairs", "–", mean(t)],
            ["Same topic", mean(same_topic & same_lang & ~t), mean(same_topic & ~same_lang & ~t)],
            ["Different topic", mean(~same_topic & same_lang), mean(~same_topic & ~same_lang)]]

    # 3. Clusters and a linear probe
    rows = []
    for k in (2, 4):
        lab = KMeans(k, n_init=10, random_state=0).fit_predict(vecs)
        rows.append([f"K-means, k = {k}", f"{adjusted_rand_score(lang, lab):.3f}", f"{adjusted_rand_score(df['meta_class'], lab):.3f}"])
    probe = cross_val_score(LogisticRegression(max_iter=2000), vecs, lang, cv=5).mean()
    kn_c, en_c = vecs[lang == "kn"].mean(0), vecs[lang == "en"].mean(0)
    centre = float(kn_c @ en_c / np.linalg.norm(kn_c) / np.linalg.norm(en_c))

    (ROOT / "eval" / "languages.md").write_text("\n\n".join([
        "# Languages", "Do the vectors group by language or by meaning? 1,622 Kannada and 1,930 English problems, "
        "cached vectors, cosine similarity. See language_map.html for the map.",
        "## Neighbours", md_table(["Test", "Result", "By chance"], neighbours),
        "## Mean cosine similarity", md_table(["Pairs of problems", "Same language", "Across languages"], sims),
        "## Clusters found without labels", "Adjusted Rand index: 0 is no agreement, 1 is a perfect match.",
        md_table(["Clustering", "Agreement with language", "Agreement with area of maths"], rows),
        f"A logistic regression tells the language from the vector {probe:.1%} of the time (5-fold cross-validation), and "
        f"the cosine between the Kannada and English centres is {centre:.3f}. Language is stored in the vectors, but "
        "in a small direction that does not decide which problems are neighbours."]) + "\n")

    points = data["points"]
    order = np.random.default_rng(0).permutation(len(points))
    colour = lambda p: LANG[p["l"]][1]
    key = (f'<span><i style="background:{LANG["kn"][1]}"></i>Kannada (dots)</span>'
           f'<span><i style="border:2.5px solid {LANG["en"][1]};box-sizing:border-box"></i>English (rings)</span>')
    panels = "".join(f'<div class="panel" id="lang-{l}"><h3>{n} only</h3><span>{int((lang == l).sum()):,} problems</span>'
                     f'{svg_points(points, data["height"], colour, lambda p, l=l: p["l"] == l, order, 1.8, f"Where the {n} problems sit")}</div>'
                     for l, (n, _) in LANG.items())
    (ROOT / "eval" / "language_map.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Setu: map of maths problems by language</title><style>
body{{margin:0;background:#fff;color:#191919;font:16px/1.5 system-ui,sans-serif}}main{{max-width:1080px;margin:0 auto;padding:24px 16px 48px}}
h1{{font-size:1.6rem;margin:0 0 4px}}h2{{font-size:1.2rem;margin:36px 0 4px}}h3{{font-size:.95rem;margin:0}}p{{max-width:70ch}}
.key{{display:flex;gap:20px;flex-wrap:wrap;margin:8px 0}}.key i{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px}}
svg{{display:block;width:100%;height:auto}}#panels{{display:grid;grid-template-columns:repeat(2,1fr);gap:20px 16px}}
.panel span{{color:#666;font-size:.85rem}}.panel svg{{border:1px solid #e2e2e2;border-radius:6px;margin-top:4px}}
</style></head><body><main>
<h1>Map of maths problems by language</h1>
<p>The same t-SNE map as the topic map. Blue dots are Kannada problems, orange rings English ones. If the model grouped by
language, the colours would form two halves; they are mixed everywhere.</p>
<div class="key" id="key">{key}</div>
<div id="main">{svg_points(points, data["height"], colour, None, order, 1.0, "t-SNE map of all problems, coloured by language")}</div>
<h2>Each language alone</h2><p>The same map twice, with one language in colour and the other in grey: both cover the whole map.</p>
<div id="panels">{panels}</div>
</main></body></html>
""")
    print((ROOT / "eval" / "languages.md").read_text())


if __name__ == "__main__":
    main()
