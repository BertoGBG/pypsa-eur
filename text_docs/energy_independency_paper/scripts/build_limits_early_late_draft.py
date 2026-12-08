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

Usage: python3 build_limits_early_late_draft.py out_dir [T_late, default 2045]   (writes fig1_limits_<T_late>.png)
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
ALLOW, BIO, INK, GRID = "#b4cbe2", _CC["solid biomass"], "#333333", "#e6e6e6"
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
T_LATE = int(sys.argv[2]) if len(sys.argv) > 2 else 2045  # 2026-12-06: the paper's slow-policy case is independence by 2045
CASES = [("Independence by about %d: the earliest with the fast policies" % round(T_early), 0.0, T_early),
         ("Independence by %d: the earliest with the slow policies" % T_LATE if T_LATE < 2050 else "Independence by 2050",
          P(T_LATE) - net(T_LATE), T_LATE)]
H = [2025, 2030, 2035, 2040, 2045, 2050]

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig = plt.figure(figsize=(12.5, 8.2))
gs = fig.add_gridspec(2, 2, width_ratios=[2.3, 1], hspace=0.52, wspace=0.18)
ROWS = []
for r, (title, s, T) in enumerate(CASES):
    Mt = lambda y: min(M0, max(0.0, max(net(y) + s, P(y)) - P(y)))
    ax = fig.add_subplot(gs[r, 0])
    bx = fig.add_subplot(gs[r, 1])
    secs = [np.array([SEC[c](y) for y in YF]) for c in FOSSIL]
    m = np.array([Mt(y) for y in YF])
    ax.stackplot(x, *secs, m, colors=[COL[c] for c in FOSSIL] + [ALLOW], alpha=0.75, edgecolor="white", linewidth=.3)
    ax.plot(x, sum(secs) + m, color="black", lw=1.8)
    ax.plot(x, [net(y) for y in YF], color="#d62728", lw=1.6, ls="--")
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
    ax.set_title("Fossil fuels", fontsize=9.5, loc="left", fontweight="bold")
    ROWS.append((ax, bx, title))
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
    bx.set_title("Solid biomass", fontsize=9.5, loc="left", fontweight="bold")
    for a in (ax, bx):
        a.set_xlim(2025, 2050.6); a.set_xticks(H if a is ax else [2025, 2035, 2050]); a.axhline(0, color="#999999", lw=.6)
        a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
handles = [Patch(color=COL[c], alpha=.75, label=f"European secure production: {NAME[c]}") for c in FOSSIL] + [
    Patch(color=ALLOW, alpha=.75, label="import allowance (any fuel)"),
    plt.Line2D([], [], color="black", lw=1.8, label="total fossil limit"),
    plt.Line2D([], [], color="#d62728", lw=1.6, ls="--", label="CO$_2$ limit (net of process CO$_2$, LULUCF correction)"),
    plt.Line2D([], [], color="#333333", lw=1, ls=(0, (4, 3)), label="independence year"),
    Patch(color=BIO, alpha=.8, label="European solid biomass potential")]
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8, frameon=False)
fig.subplots_adjust(left=0.07, right=0.975, top=0.92, bottom=0.13)
from matplotlib.patches import FancyBboxPatch  # noqa: E402
for ax, bx, title in ROWS:  # one card per row: both limits apply together
    pa, pb = ax.get_position(), bx.get_position()
    x0, x1, y0, y1 = pa.x0 - 0.062, pb.x1 + 0.012, pa.y0 - 0.048, pa.y1 + 0.068
    fig.patches.append(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.008",
                                      transform=fig.transFigure, facecolor="none", edgecolor="#d0d0d0", lw=.8, zorder=-1))  # no grey fill (2026-12-08)
    fig.text(x0 + 0.01, y1 - 0.012, title, fontsize=12, fontweight="bold", va="top", ha="left")
fig.savefig(f"{out_dir}/fig1_limits_{T_LATE}.png", dpi=200)
print("wrote", f"{out_dir}/fig1_limits_{T_LATE}.png", "| early T =", round(T_early, 1), "| s_late =", round(P(T_LATE) - net(T_LATE), 1))
