"""
DRAFT (2026-12-02, not in the paper): Fig. 1 with early (about 2036) and late (2050) energy independence.

One construction for both: the fossil limit follows the net CO2 limit shifted up by s_T until it meets
European secure production P(t) in the independence year T, then stays at P(t):
    L_T(t) = max(net(t) + s_T, P(t)),   s_T = P(T) - net(T)   (early: s = 0, T about 2036; late: T = 2050)
    M_T(t) = min(M(2025), L_T(t) - P(t))   import allowance, capped at today's imports
Each fuel may always use up to its own European secure production P_c(t) without counting as import
(coloured stack); the allowance M_T(t) on top may be used by any fuel (free mix, total import cap);
from T on, M_T = 0 and every fuel stays within its own European production.
Right: solid biomass imports, same shape: B0 * M_T(t) / M(2025), B0 = 21.5 TWh.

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
B0 = 21.5  # TWh, solid biomass imports at the start

net = lambda y: g["eu"](y) - dlt(y) - PROC(y)  # net CO2 limit (LULUCF correction, net of process CO2)
M0 = max(net(2025), P(2025)) - P(2025)
x = np.array(YF)
T_early = next(y for y in YF if net(y) <= P(y))
CASES = [("Early independence (about %d): the CO$_2$ limit sets the pace" % round(T_early), 0.0, T_early),
         ("Late independence (2050): the CO$_2$ limit shifted up by %.0f Mt" % (P(2050) - net(2050)),
          P(2050) - net(2050), 2050)]
H = [2025, 2030, 2035, 2040, 2045, 2050]

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(2, 2, figsize=(12, 8.2), gridspec_kw={"width_ratios": [2.3, 1]}, sharex=True)
for r, (title, s, T) in enumerate(CASES):
    Mt = lambda y: min(M0, max(0.0, max(net(y) + s, P(y)) - P(y)))
    ax, bx = axes[r]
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
    # biomass imports: same shape
    b = B0 * m / M0
    bx.fill_between(x, 0, b, color=BIO, alpha=0.75, lw=0)
    bx.plot(x, b, color=BIO, lw=1.8)
    for y in H:
        v = B0 * Mt(y) / M0
        if v < 0.05 and y != 2050 and B0 * Mt(y - 5) / M0 < 0.05:
            continue
        bx.text(y + (0.35 if y == 2025 else (-0.35 if y == 2050 else 0)), v + 0.6, f"{v:.1f}",
                ha="left" if y == 2025 else ("right" if y == 2050 else "center"), va="bottom", fontsize=7.5, color="#4f6b1a", fontweight="bold")
    bx.axvline(T, color="#333333", lw=1, ls=(0, (4, 3)))
    bx.set_ylim(0, 27); bx.set_ylabel("TWh/yr")
    bx.set_title("Solid biomass imports: same shape\n21.5 TWh $\\times$ allowance / allowance(2025)", fontsize=9, loc="left", fontweight="bold")
    for a in (ax, bx):
        a.set_xlim(2025, 2050.6); a.set_xticks(H); a.axhline(0, color="#999999", lw=.6)
        a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
handles = [Patch(color=COL[c], alpha=.75, label=f"European secure production: {NAME[c]}") for c in FOSSIL] + [
    Patch(color=ALLOW, alpha=.75, label="import allowance (any fuel; label: MtCO$_2$)"),
    plt.Line2D([], [], color="black", lw=1.8, label="total fossil limit"),
    plt.Line2D([], [], color="#d62728", lw=1.6, ls="--", label="CO$_2$ limit (net of process CO$_2$, LULUCF correction)"),
    plt.Line2D([], [], color="#d62728", lw=1.2, ls=":", label="CO$_2$ limit shifted up (late independence)"),
    plt.Line2D([], [], color="#333333", lw=1, ls=(0, (4, 3)), label="independence year"),
    Patch(color=BIO, alpha=.75, label="solid biomass import limit")]
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, 0.085, 1, 1))
fig.savefig(f"{out_dir}/fig1_limits_early_late_draft.png", dpi=200)
print("wrote", f"{out_dir}/fig1_limits_early_late_draft.png", "| early T =", round(T_early, 1))
