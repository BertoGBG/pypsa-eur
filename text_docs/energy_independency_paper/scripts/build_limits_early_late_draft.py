"""
DRAFT (2026-12-02, not in the paper): Fig. 1 with early (about 2036) and late (2050) energy independence.

One construction for both: the fossil limit follows the net CO2 limit shifted up by s_T until it meets
European secure production P(t) in the independence year T, then stays at P(t):
    L_T(t) = max(net(t) + s_T, P(t)),   s_T = P(T) - net(T)   (early: s = 0, T about 2036; late: T = 2050)
    M_T(t) = min(M(2025), L_T(t) - P(t))   import allowance, capped at today's imports
Each fuel may always use up to its own European secure production P_c(t) without counting as import
(coloured stack); the allowance M_T(t) on top may be used by any fuel (free mix, total import cap);
from T on, M_T = 0 and every fuel stays within its own European production.
Right: solid biomass, European supply plus an import allowance of the same shape: B0 * M_T(t) / M(2025),\nwith B0 = European biomass supply 2025 x today's fossil import ratio M(2025) / P(2025) (about 1909 TWh).

Usage: python3 build_limits_early_late_draft.py out_dir   (writes fig1_limits_early_late_draft.png)
"""
import contextlib
import io
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv
sys.argv = ["build_limit_options.py", os.path.join(out_dir, "_lo")]
g = {"__file__": os.path.join(HERE, "build_limit_options.py"), "__name__": "lo"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(g["__file__"]).read(), g)
sys.argv = _argv
P, SEC, PROC, YF, dlt = g["P"], g["SEC"], g["PROC"], g["YF"], g["dlt"]
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as _CC  # noqa: E402

FOSSIL = ["oil", "gas", "coal", "lignite"]
NAME = {"oil": "oil", "gas": "natural gas", "coal": "hard coal", "lignite": "lignite"}
COL = {"oil": _CC["oil"], "gas": _CC["gas"], "coal": _CC["coal"], "lignite": "#c49c94"}
ALLOW, BIO, INK, GRID = "#6b8fb3", _CC["solid biomass"], "#333333", "#e6e6e6"
# European solid biomass potential, TWh/yr (ENSPRESO medium; sum over the 50 nodes of
# resources/main_bt1/biomass_potentials_<year>.csv): ("solid biomass", "unsustainable solid biomass"), shown merged
BIO_POT = {2025: (13.6, 1210.1), 2030: (354.0, 798.7), 2035: (687.8, 399.3), 2040: (1024.9, 0.0),
           2045: (1025.1, 0.0), 2050: (1025.5, 0.0)}
BIO_U = "#b5c98a"

net = lambda y: g["eu"](y) - dlt(y) - PROC(y)  # net CO2 limit (LULUCF correction, net of process CO2)
M0 = max(net(2025), P(2025)) - P(2025)
# biomass import allowance at the start: today's fossil import ratio (M0 / P(2025)) applied to the European biomass supply
B0 = sum(BIO_POT[2025]) * M0 / P(2025)
x = np.array(YF)
T_early = next(y for y in YF if net(y) <= P(y))
CASES = [("Early independence (about %d): the CO$_2$ limit sets the pace" % round(T_early), 0.0, T_early),
         ("Late independence (2050): the CO$_2$ limit shifted up by %.0f Mt" % (P(2050) - net(2050)),
          P(2050) - net(2050), 2050)]
H = [2025, 2030, 2035, 2040, 2045, 2050]

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig = plt.figure(figsize=(12.5, 8.6))
gs = fig.add_gridspec(2, 2, width_ratios=[2.3, 1], hspace=0.32, wspace=0.18)
for r, (title, s, T) in enumerate(CASES):
    Mt = lambda y: min(M0, max(0.0, max(net(y) + s, P(y)) - P(y)))
    ax = fig.add_subplot(gs[r, 0])
    sub = gs[r, 1].subgridspec(2, 1, height_ratios=[1.9, 1], hspace=0.55)
    bx, cx = fig.add_subplot(sub[0]), fig.add_subplot(sub[1])
    secs = [np.array([SEC[c](y) for y in YF]) for c in FOSSIL]
    m = np.array([Mt(y) for y in YF])
    ax.stackplot(x, *secs, m, colors=[COL[c] for c in FOSSIL] + [ALLOW], alpha=0.75, edgecolor="white", linewidth=.3)
    ax.plot(x, sum(secs) + m, color="black", lw=1.8)
    ax.plot(x, [net(y) for y in YF], color="#d62728", lw=1.6, ls="--")
    if s > 0:
        ax.plot(x, [net(y) + s for y in YF], color="#d62728", lw=1.2, ls=":")
        ax.annotate("CO$_2$ limit + %.0f Mt\n(sets the pace of the allowance)" % s, (2037, net(2037) + s),
                    xytext=(2040.5, 2300), fontsize=8, color="#d62728", arrowprops=dict(arrowstyle="-", color="#d62728", lw=.7))
    ax.axvline(T, color="#333333", lw=1, ls=(0, (4, 3)))
    # explanation of the two regimes
    if T < 2049:
        ax.text(T - 0.4, 3650, "before %d:\ntotal import cap,\nfree fuel mix" % round(T), ha="right", va="top", fontsize=8)
        ax.text(T + 0.4, 3650, "from %d: no imports,\neach fuel within its own\nEuropean production" % round(T), ha="left", va="top", fontsize=8)
    else:
        ax.text(T - 0.4, 3650, "until 2050: total import cap,\nfree fuel mix", ha="right", va="top", fontsize=8)
        ax.text(T - 0.4, 3250, "2050: each fuel within\nits European production", ha="right", va="top", fontsize=8)
    for y in H:
        v = Mt(y)
        if v > 1:
            ax.text(y + (0.35 if y == 2025 else 0), P(y) + v + 45, f"{v:.0f}", ha="left" if y == 2025 else "center", va="bottom", fontsize=7.5, color="#2f5f8f", fontweight="bold")
    ax.set_ylim(-300, 3800); ax.set_ylabel("MtCO$_2$/yr")
    ax.set_title(title, fontsize=10, loc="left", fontweight="bold")
    # solid biomass: European potential (ENSPRESO medium) as the base, import limit on top (same shape)
    dom = np.interp(x, H, [sum(BIO_POT[y]) for y in H])
    b = B0 * m / M0
    bx.stackplot(x, dom, b, colors=[BIO, ALLOW], alpha=0.8, edgecolor="white", linewidth=.3)
    bx.plot(x, dom + b, color="black", lw=1.2)
    for y in H:
        v = B0 * Mt(y) / M0
        if v > 0.5 and not (y > 2025 and abs(v - B0 * Mt(y - 5) / M0) < 0.5):
            bx.text(y + (0.4 if y == 2025 else 0), sum(BIO_POT[y]) + v + 25, f"{v:.0f}", ha="left" if y == 2025 else "center",
                    va="bottom", fontsize=7.5, color="#2f5f8f", fontweight="bold")
    for y in (2025, 2035, 2050):
        bx.text(y + (0.4 if y == 2025 else (-0.4 if y == 2050 else 0)), 60, f"{sum(BIO_POT[y]):.0f}",
                ha="left" if y == 2025 else ("right" if y == 2050 else "center"), fontsize=7.5, color="white", fontweight="bold")
    bx.axvline(T, color="#333333", lw=1, ls=(0, (4, 3)))
    bx.set_ylim(0, 3500); bx.set_ylabel("TWh/yr")
    bx.set_title("Solid biomass: European supply (white)\n+ import allowance (blue), TWh/yr", fontsize=9, loc="left", fontweight="bold")
    # same slope: both allowances as % of 2025
    cx.plot(x, 100 * m / M0, color=ALLOW, lw=3.2, solid_capstyle="butt")
    cx.plot(x, 100 * b / B0, color=BIO, lw=1.4, ls=(0, (3, 2)))
    cx.axvline(T, color="#333333", lw=1, ls=(0, (4, 3)))
    cx.set_ylim(0, 112); cx.set_yticks([0, 50, 100]); cx.set_ylabel("% of 2025")
    cx.set_title("Same slope: fossil allowance (blue) and\nbiomass import allowance (green dashed)", fontsize=8, loc="left", fontweight="bold")
    for a in (ax, bx, cx):
        a.set_xlim(2025, 2050.6); a.set_xticks(H if a is ax else [2025, 2035, 2050]); a.axhline(0, color="#999999", lw=.6)
        a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
handles = [Patch(color=COL[c], alpha=.75, label=f"European secure production: {NAME[c]}") for c in FOSSIL] + [
    Patch(color=ALLOW, alpha=.75, label="import allowance (any fuel; label: MtCO$_2$)"),
    plt.Line2D([], [], color="black", lw=1.8, label="total fossil limit"),
    plt.Line2D([], [], color="#d62728", lw=1.6, ls="--", label="CO$_2$ limit (net of process CO$_2$, LULUCF correction)"),
    plt.Line2D([], [], color="#d62728", lw=1.2, ls=":", label="CO$_2$ limit shifted up (late independence)"),
    plt.Line2D([], [], color="#333333", lw=1, ls=(0, (4, 3)), label="independence year"),
    Patch(color=BIO, alpha=.8, label="European solid biomass: today's use, replaced by ENSPRESO medium by 2040"),
    Patch(color=ALLOW, alpha=.8, label="solid biomass import allowance: %.0f TWh x allowance / allowance(2025)" % B0)]
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8, frameon=False)
fig.subplots_adjust(left=0.06, right=0.98, top=0.95, bottom=0.14)
fig.savefig(f"{out_dir}/fig1_limits_early_late_draft.png", dpi=200)
print("wrote", f"{out_dir}/fig1_limits_early_late_draft.png", "| early T =", round(T_early, 1))
