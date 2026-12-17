"""Topic by topic: does each topic stay together at 4 bits and 1 bit? Cached vectors only, no API calls."""
import json, re, runpy
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image, ImageDraw, ImageFont
from sklearn.manifold import TSNE

HERE = Path(__file__).parent
q = runpy.run_path(str(HERE / "formats_lib.py"))
V, lang, topic, pairs, unit, FORMATS, ROOT = q["V"], q["lang"], q["topic"], q["pairs"], q["unit"], q["FORMATS"], q["ROOT"]
PICK = ["fp32 (as received)", "4-bit float E2M1, scaled", "1-bit sign only"]
SHORT = ["fp32 (8 KB)", "4-bit float (1 KB)", "1-bit (0.25 KB)"]
D = json.loads(re.search(r"const D=(\{.*?\});\n", (ROOT / "eval" / "topic_map.html").read_text(), re.S).group(1))
TOPICS = D["topics"]

# --- t-SNE per format (cached to disk so the drawing can be redone quickly)
cache = HERE / "tsne_xy.npz"
if cache.exists():
    xys = list(np.load(cache)["xy"])
else:
    xys = []
    for name in PICK:
        Q = unit(FORMATS[name][1](V.copy()).astype(np.float32))
        xys.append(TSNE(metric="cosine", perplexity=30, init="pca", random_state=0).fit_transform(Q))
        print("t-SNE", name, flush=True)
    ref = xys[0] - xys[0].mean(0)
    for i in range(1, 3):                                   # rotate onto the fp32 map so panels line up by eye
        x = xys[i] - xys[i].mean(0); u, _, vt = np.linalg.svd(x.T @ ref); xys[i] = x @ (u @ vt)
    xys[0] = ref
    np.savez(cache, xy=np.array(xys))

# --- per-topic scores in the full 2048-d space
twin = (pairs[:, None] == pairs[None, :]) & (pairs[:, None] >= 0)
rows = {t: {"topic": t, "problems": int((topic == t).sum())} for t in TOPICS}
S0 = V @ V.T; np.fill_diagonal(S0, -np.inf); nn0 = np.argsort(-S0, 1)[:, :10]
for name, short in zip(PICK, SHORT):
    Q = unit(FORMATS[name][1](V.copy()).astype(np.float32))
    S = Q @ Q.T; np.fill_diagonal(S, -np.inf)
    near = np.where(twin, -np.inf, S).argmax(1)
    nn = np.argsort(-S, 1)[:, :10]
    keep = np.array([len(set(a) & set(b)) / 10 for a, b in zip(nn, nn0)])
    for t in TOPICS:
        m = topic == t
        rows[t][f"{short}: nearest same topic"] = (topic[near][m] == t).mean()
        if name != PICK[0]:
            rows[t][f"{short}: 10 nearest same as fp32"] = keep[m].mean()
tab = pd.DataFrame(rows.values())
tab.to_csv(HERE / "topics.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
print((tab.set_index("topic") * 1).round(3).to_string())

# --- panels: one row per topic, one column per format; 3 images
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", s)
reg = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", s)
P, PAD, LEFT, HEAD = 330, 14, 250, 70
spans = [(x.min(0), x.max(0)) for x in xys]
fp = tab.set_index("topic")
for part, chunk in enumerate(np.array_split(np.arange(len(TOPICS)), 3), 1):
    img = Image.new("RGB", (LEFT + 3 * (P + PAD) + PAD, HEAD + len(chunk) * (P + PAD) + PAD), "white")
    d = ImageDraw.Draw(img)
    d.text((PAD, 12), f"Each topic at three storage sizes ({part} of 3). Blue dots Kannada, orange rings English, grey the rest.", fill="#191919", font=font(19))
    for c, short in enumerate(SHORT):
        d.text((LEFT + PAD + c * (P + PAD), 42), short, fill="#191919", font=font(19))
    for r, ti in enumerate(chunk):
        t = TOPICS[ti]; m = topic == t; y0 = HEAD + r * (P + PAD)
        d.text((PAD, y0 + 6), t, fill="#191919", font=font(18))
        d.text((PAD, y0 + 34), f"{m.sum()} problems", fill="#6b6b6b", font=reg(16))
        for c, short in enumerate(SHORT):
            d.text((PAD, y0 + 64 + 26 * c), f"{short.split(' (')[0]}: {fp.loc[t, f'{short}: nearest same topic']:.0%}", fill="#3a3a3a", font=reg(16))
        d.text((PAD, y0 + 64 + 26 * 3), "nearest problem, same topic", fill="#9c9c9c", font=reg(14))
        for c, xy in enumerate(xys):
            lo, hi = spans[c]; s = (P - 16) / (hi - lo).max(); x0 = LEFT + PAD + c * (P + PAD)
            d.rectangle([x0, y0, x0 + P, y0 + P], outline="#d4d4d4")
            pt = lambda i: (x0 + 8 + (xy[i, 0] - lo[0]) * s, y0 + P - 8 - (xy[i, 1] - lo[1]) * s)
            for i in np.flatnonzero(~m):
                x, y = pt(i); d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill="#dcdcdc")
            for i in np.flatnonzero(m & (lang == "en")):
                x, y = pt(i); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline="#f47230", width=2)
            for i in np.flatnonzero(m & (lang == "kn")):
                x, y = pt(i); d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill="#257de0")
    img.save(HERE / "img" / f"tsne_topics_{part}.png")
print("saved")
