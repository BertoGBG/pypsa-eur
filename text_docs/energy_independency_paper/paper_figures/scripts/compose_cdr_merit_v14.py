"""
Paper v14 (2026-12-27), Supplemental Note S14: CDR merit order in 2050 of the four systems of v14, stacked (from compose_cdr_merit_v12.py). The
panels are the PDFs written on the cluster by cdr_myopic/plot_CDR_merit_order.py <run> --horizon 2050
(cluster/run_cdr_merit_v12.sh; copied to data/v12/cdr_merit_panels/cdr_merit_<run>.pdf); internal title and notes cropped.
Usage: python3 compose_cdr_merit_v12.py <panels_dir> <out_png>
"""
import sys

import fitz
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]
# CO2 price in 2050 (CO2 limit dual) and like-for-like dual, data/v14/summary_v14.csv
R = [("lulucfoff_ui_current_policies", "(a) Current policies (CO$_2$ price 177 EUR/t, like-for-like 90 EUR/t)"),
     ("ui_current_policies", "(b) Current policies + land-sink correction (348 EUR/t)"),
     ("early_v12", "(c) Independent by 2036 + land-sink correction (405 EUR/t)"),
     ("ind2045_v12", "(d) Independent by 2045 + land-sink correction (423 EUR/t)")]
fig, axs = plt.subplots(len(R), 1, figsize=(11, 4.4 * len(R)))
for ax, (r, ti) in zip(axs, R):
    pg = fitz.open(f"{D}/cdr_merit_{r}.pdf")[0]
    W, H = pg.rect.width, pg.rect.height
    pix = pg.get_pixmap(dpi=200, clip=fitz.Rect(0, H * 0.05, W, H * 0.905))
    ax.imshow(np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)); ax.axis("off")
    ax.set_title(ti, fontsize=11, loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(OUT, dpi=170); print("wrote", OUT)
