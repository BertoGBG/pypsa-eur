"""
Paper v13 (2026-12-24), Figure 3: price shocks in one figure. (a) calm year vs shock year against current policies (P6),
(b) exposure by fuel per pathway (P2b); both drawn by scripts/shock_visual_proposals_v12.py in paper mode
(PAPER=1 python3 scripts/shock_visual_proposals_v12.py <dir>), stacked here with panel letters.
Usage: python3 paper_figures/scripts/compose_v13_fig3.py <dir with P6 and P2b> <out_png>
"""
import sys

import matplotlib
import matplotlib.image as mpimg

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
a = mpimg.imread(f"{src}/P6_calm_vs_shock_year.png")
b = mpimg.imread(f"{src}/P2b_exposure_stack_by_fuel.png")
W = 12.0
ha, hb = W * a.shape[0] / a.shape[1], W * b.shape[0] / b.shape[1]
fig, axes = plt.subplots(2, 1, figsize=(W, ha + hb + 0.5), gridspec_kw={"height_ratios": [ha, hb]}, facecolor="white")
for ax, im, lab, ttl in ((axes[0], a, "a", "Calm year and shock year, against current policies"),
                         (axes[1], b, "b", "Exposure by fuel: extra cost of doubling each fuel price")):
    ax.imshow(im)
    ax.axis("off")
    ax.set_title(f"{lab}  {ttl}", loc="left", fontsize=12, fontweight="bold", family=["Helvetica", "DejaVu Sans"])
fig.tight_layout(h_pad=1.2)
fig.savefig(out, dpi=220, facecolor="white", bbox_inches="tight")
print("wrote", out)
