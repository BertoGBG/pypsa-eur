"""
Common style of the energy-independence paper figures (2026-11-30).

One colour per energy carrier, used in all figures of the paper and the
Supplemental (user decision 2026-11-30). Scenario colours/styles are kept
separate from carrier colours.
"""

CARRIER_COLORS = {
    "oil": "#555555",        # dark grey (PyPSA-Eur's #c9c9c9 is too light for lines)
    "gas": "#e05b09",        # orange, PyPSA-Eur gas
    "coal": "#8c564b",       # brown: hard coal and lignite share one colour
    "lignite": "#8c564b",
    "coal and lignite": "#8c564b",
    "biomass": "#6b8e23",    # green
    "solid biomass": "#6b8e23",
}
CARRIER_LABELS = {"oil": "Oil", "gas": "Natural gas", "coal": "Hard coal", "lignite": "Lignite",
                  "coal and lignite": "Coal and lignite", "biomass": "Solid biomass"}
