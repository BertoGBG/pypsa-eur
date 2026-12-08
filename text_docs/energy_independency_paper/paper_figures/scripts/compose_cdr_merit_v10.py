"""
Paper v10 (2026-12-06), Supplemental: CDR merit order in 2050 of the three fast-policy runs, stacked. The panels are the
PDFs written on the cluster by scripts/cdr_myopic/plot_CDR_merit_order.py <run> --horizon 2050
(results/<run>/graphics/CDR_merit_order_2050.pdf, copied to figures/draft/cdr_merit_<run>.pdf); the internal title and notes are cropped.
Usage: python3 compose_cdr_merit_v10.py figures/draft
"""
import sys

import fitz
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

D = sys.argv[1]
R = [("ui_fast", "(a) Unlimited imports (CO$_2$ price 396 EUR/t)"), ("early_fast", "(b) Early independence, 2036 (381 EUR/t)"),
     ("late_fast", "(c) Late independence, 2050 (433 EUR/t)")]
fig, axs = plt.subplots(3, 1, figsize=(11, 13.5))
for ax, (r, ti) in zip(axs, R):
    pg = fitz.open(f"{D}/cdr_merit_{r}.pdf")[0]
    W, H = pg.rect.width, pg.rect.height
    pix = pg.get_pixmap(dpi=200, clip=fitz.Rect(0, H * 0.05, W, H * 0.905))
    ax.imshow(np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)); ax.axis("off")
    ax.set_title(ti, fontsize=11, loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(f"{D}/si_cdr_merit_2050.png", dpi=170); print("wrote", f"{D}/si_cdr_merit_2050.png")
