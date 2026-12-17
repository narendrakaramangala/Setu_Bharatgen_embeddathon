"""t-SNE maps of fp32, 4-bit (E2M1, scaled) and 1-bit vectors, same settings as topics.py. Cached vectors only, no API calls."""
import sys, runpy
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sklearn.manifold import TSNE, trustworthiness

HERE = Path(__file__).parent
q = runpy.run_path(str(HERE / "formats_lib.py"))
V, lang, meta, unit, FORMATS = q["V"], q["lang"], q["meta"], q["unit"], q["FORMATS"]
PICK = ["fp32 (as received)", "4-bit float E2M1, scaled", "1-bit sign only"]
TITLE = ["fp32: 8 KB per problem", "4-bit float (your idea): 1 KB", "1-bit sign: 0.25 KB"]

xys, stats = [], []
for name in PICK:
    Q = unit(FORMATS[name][1](V.copy()).astype(np.float32))
    xy = TSNE(metric="cosine", perplexity=30, init="pca", random_state=0).fit_transform(Q)
    xys.append(xy)
    trust = trustworthiness(V, xy, n_neighbors=10, metric="cosine")     # judged against the fp32 neighbours
    print(f"{name}: trustworthiness vs fp32 neighbours {trust:.3f}", flush=True)
    stats.append(trust)

# rotate/flip each map onto the fp32 one (orthogonal Procrustes), so they can be compared by eye
ref = xys[0] - xys[0].mean(0)
for i in range(1, len(xys)):
    x = xys[i] - xys[i].mean(0)
    u, _, vt = np.linalg.svd(x.T @ ref)
    xys[i] = x @ (u @ vt)
xys[0] = ref
nn = lambda xy: np.argsort(((xy[:, None] - xy[None]) ** 2).sum(-1), 1)[:, 1:11]
base = nn(xys[0])
for name, xy in zip(PICK[1:], xys[1:]):
    o = np.mean([len(set(a) & set(b)) / 10 for a, b in zip(nn(xy), base)])
    print(f"{name}: 10 nearest on the map same as on the fp32 map {o:.1%}")

META = {"Arithmetic": "#257de0", "Algebra (patterns)": "#f47230", "Geometry": "#00b894", "Measurement and data": "#b0307a"}
P, PAD, TOP = 620, 24, 70
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", s) if Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf").exists() else ImageFont.load_default()
img = Image.new("RGB", (3 * P + 4 * PAD, 2 * (P + TOP) + 3 * PAD + 50), "white")
d = ImageDraw.Draw(img)
d.text((PAD, 14), "Same t-SNE settings, three storage sizes. Top: area of maths. Bottom: language (blue Kannada, orange English).", fill="#191919", font=font(22))
for col, (xy, title, t) in enumerate(zip(xys, TITLE, stats)):
    lo, hi = xy.min(0), xy.max(0)
    s = (P - 20) / (hi - lo).max()
    for row in range(2):
        ox, oy = PAD + col * (P + PAD), 50 + PAD + row * (P + TOP + PAD)
        d.text((ox, oy), title if row == 0 else f"trustworthiness {t:.2f}", fill="#191919", font=font(24 if row == 0 else 20))
        d.rectangle([ox, oy + TOP - 30, ox + P, oy + TOP - 30 + P], outline="#d4d4d4")
        order = np.random.default_rng(0).permutation(len(xy))
        for i in order:
            x = ox + 10 + (xy[i, 0] - lo[0]) * s
            y = oy + TOP - 20 + P - 20 - (xy[i, 1] - lo[1]) * s
            if row == 0:
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=META.get(meta[i], "#9c9c9c"))
            elif lang[i] == "kn":
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill="#257de0")
            else:
                d.ellipse([x - 5, y - 5, x + 5, y + 5], outline="#f47230", width=2)
x0 = PAD
for m, c in META.items():
    d.ellipse([x0, img.height - 34, x0 + 14, img.height - 20], fill=c); d.text((x0 + 20, img.height - 40), m, fill="#191919", font=font(20)); x0 += 300
img.save(HERE / "img" / "tsne_by_format.png")
print("saved")
