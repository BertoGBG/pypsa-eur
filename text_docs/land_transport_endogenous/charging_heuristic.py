"""
Heuristic for the charging infrastructure of battery-electric cars (2026-12-12): installed charging capacity and annual
infrastructure cost per MWh of electricity charged, built from one consistent study of charging needs and one table of
charger costs.

Charging needs (Germany 2030, reference scenario): NOW GmbH / Reiner Lemoine Institut (2024), "Ladeinfrastruktur nach
2025/2030: Szenarien fuer den Markthochlauf", Neuauflage 2024:
  - 37.8 TWh charged per year (p. 4, p. 23); 13.4 million BEV and 3.2 million PHEV (p. 12, Fig. 3)
  - energy by location, Table 06 (p. 23): home 45.0 %, workplace 12.7 %, customer car park 3.7 %, kerbside 15.8 %,
    urban fast-charging hub 7.5 %, motorway hub 15.3 % (public 42.3 %)
  - power by location, Table 03 (p. 14): home 11 kW, workplace 22 kW, customer car park mean 27 kW (84 % 22 kW,
    16 % 50 kW), kerbside 23 kW (96 % 22 kW, 4 % 50 kW), urban hub 210 kW (43 % 150, 54 % 250, 3 % 350 kW),
    motorway hub 265 kW (5 % 150, 75 % 250, 20 % 350 kW)
  - energy per public point and day (p. 23, Table 07): normal points 43-49 kWh/d, HPC about 350 kWh/d
  - E-Pkw with a home charger: 50-70 % depending on the scenario (p. 13); reference taken as 60 %
  - check values: 520,000 public points of which 68,000 HPC; installed public power 23.3-32.4 GW; 1.8 kW per BEV (p. 29)
Charger costs (2030, real 2021 EUR, per charge point incl. grid connection): Agora Verkehrswende (2022), Table 1
"Abschaetzung der Kosten je Leistungsklasse der Ladepunkte beim erwarteten Ausbaustand 2030": AC 11 kW 4.5 kEUR,
DC 50 kW 40, DC 150 kW 80, DC 350 kW 190 kEUR; O&M (NPM 2020): 250 EUR/point/yr up to 22 kW, 600 EUR/point/yr 50-350 kW.
Home wallbox: technology-data "Charging infrastructure slow (purely) battery electric vehicles passenger cars", 2030,
1,263.6 EUR per point, FOM 1.8 %/yr (Fraunhofer ISE).
Lifetime of chargers: 30 years (technology-data, all charging rows; Lanz et al. 2022 use 15); discount rate 7 % (commercial sites,
Lanz et al. 2022, Nat. Commun. 13:5277, Methods).
ASSUMPTIONS marked "assumed" below are not from the sources and are the main levers of a sensitivity.
Usage: python3 charging_heuristic.py
"""
E = 37.8e6  # MWh charged per year
FLEET_BEV, FLEET_PHEV = 13.4e6, 3.2e6
HOME_SHARE_CARS = 0.60  # share of E-Pkw with a home charger (50-70 % in the study; reference assumed 60 %)
r, n = 0.07, 30
crf = r / (1 - (1 + r) ** -n)

# cost per point (EUR) for a power class, interpolated linearly in kW between the Agora classes
AGORA = [(11, 4500), (50, 40000), (150, 80000), (350, 190000)]


def cost_point(kw):
    pts = AGORA
    if kw <= pts[0][0]:
        return pts[0][1]
    for (k0, c0), (k1, c1) in zip(pts, pts[1:]):
        if kw <= k1:
            return c0 + (c1 - c0) * (kw - k0) / (k1 - k0)
    return pts[-1][1]


def om_point(kw):
    return 250.0 if kw <= 22 else 600.0


# location: share of energy, power mix {kW: share of points}, energy per point and day (kWh/d) or None (derived)
LOC = {
    "home": (0.450, {11: 1.0}, None),
    "workplace": (0.127, {22: 1.0}, 27.5),      # assumed: like public AC at Agora's 25-30 kWh/d
    "customer car park": (0.037, {22: 0.84, 50: 0.16}, 46.0),   # NOW Table 07: 43-49 kWh/d
    "kerbside": (0.158, {22: 0.96, 50: 0.04}, 46.0),
    "urban hub": (0.075, {150: 0.43, 250: 0.54, 350: 0.03}, 350.0),
    "motorway hub": (0.153, {150: 0.05, 250: 0.75, 350: 0.20}, 350.0),
}
rows = []
for loc, (sh, mix, kwh_d) in LOC.items():
    energy = sh * E
    if loc == "home":
        points = HOME_SHARE_CARS * (FLEET_BEV + FLEET_PHEV)
        capex_pt, om_pt = 1263.6, 0.018 * 1263.6
    else:
        points = energy * 1e3 / (kwh_d * 365)
        capex_pt = sum(s * cost_point(k) for k, s in mix.items())
        om_pt = sum(s * om_point(k) for k, s in mix.items())
    kw = sum(s * k for k, s in mix.items())
    rows.append((loc, sh, energy, points, kw, points * kw / 1e6, points * capex_pt / 1e9, points * (capex_pt * crf + om_pt) / 1e9))

print(f"{'location':18s} {'energy':>7s} {'points':>10s} {'kW/pt':>6s} {'GW':>6s} {'capex bnEUR':>11s} {'annual bnEUR/yr':>15s}")
for loc, sh, en, pts, kw, gw, cap, ann in rows:
    print(f"{loc:18s} {100 * sh:6.1f}% {pts:10,.0f} {kw:6.0f} {gw:6.1f} {cap:11.2f} {ann:15.2f}")
tot = {k: sum(x[i] for x in rows) for k, i in (("gw", 5), ("cap", 6), ("ann", 7))}
pub = [x for x in rows if x[0] not in ("home", "workplace")]
pub_gw = sum(x[5] for x in pub); pub_pts = sum(x[3] for x in pub); hpc_pts = sum(x[3] for x in rows if "hub" in x[0])
print(f"\ncheck against NOW: public points {pub_pts:,.0f} (study 520,000), HPC points {hpc_pts:,.0f} (68,000), "
      f"public power {pub_gw:.1f} GW (23.3-32.4), kW public per BEV {pub_gw * 1e6 / FLEET_BEV:.2f} (1.8)")
print(f"installed charging capacity per energy charged: all {tot['gw'] * 1e3 / (E / 1e3):.2f} kW per MWh/yr, "
      f"public {pub_gw * 1e3 / (E / 1e3):.2f} kW per MWh/yr")
print(f"capital cost {tot['cap'] * 1e9 / E:.0f} EUR per MWh/yr of charging; annual cost (CRF {crf:.4f}, {n} yr, {100 * r:.0f} %, incl. O&M) "
      f"{tot['ann'] * 1e9 / E:.0f} EUR per MWh charged")
for loc, sh, en, pts, kw, gw, cap, ann in rows:
    print(f"   {loc:18s} {ann * 1e9 / en:6.0f} EUR/MWh at this location")


# ---------------------------------------------------------------------------------------------------------------------
# Heavy vehicles (added 2026-12-12). PyPSA-Eur's land-transport demand is all road transport plus non-electric rail
# (build_transport_demand.py: "total road" + "total rail" - "electricity rail"). Road energy by segment (energy_totals,
# EU, TWh): passenger cars 2,297 + two-wheel 48, light-duty freight (vans) 441, other road passenger (buses) 196,
# heavy-duty freight (trucks) 766, total road 3,747. Shares are taken as shares of the electricity charged (the
# efficiency gain of electric drive is similar across segments; a simplification).
SEG = {"cars and two-wheelers": (2297 + 48) / 3747, "vans": 441 / 3747, "buses": 196 / 3747, "trucks": 766 / 3747}

# Trucks: ICCT (2025), Charging infrastructure needs for battery electric trucks in the EU by 2030 (EU-27, 2030):
#  installed power 22-28 GW, of which overnight charging 15-19 GW (>2/3; p. 22) and public fast (150-350 kW) plus
#  ultrafast MCS (750 kW) about 29 % (p. 22); MCS about 15 % of the power (p. 3); overnight chargers 80 % 50/100 kW DC,
#  20 % 22 kW AC (p. 23); energy-based utilisation 24 % overnight (p. 20), 15 % public fast and ultrafast (p. 21).
POWER_SHARE = {"overnight": 0.68, "CCS 350 kW": 0.14, "MCS 750 kW": 0.15}
UTIL = {"overnight": 0.24, "CCS 350 kW": 0.15, "MCS 750 kW": 0.15}
energy_w = {k: POWER_SHARE[k] * UTIL[k] for k in POWER_SHARE}
truck_energy_share = {k: v / sum(energy_w.values()) for k, v in energy_w.items()}
# cost per kW incl. grid connection: overnight = 20 % AC 22 kW (Agora 4.5 kEUR), 40 % DC 50 kW (40 kEUR), 40 % DC 100 kW
# (60 kEUR, interpolated) [assumed 50/50 split of the 80 % DC]; CCS 350 kW = Agora 190 kEUR; MCS = Ploetz et al. (2025,
# EVS38, Table 1) 2030: hardware 303-437 + installation 85-108 kEUR/MW + 900 kEUR grid per 8-MW station -> 501-658,
# central 580 EUR/kW, O&M 3 % of capex per year.
on_mix = {22: 0.2, 50: 0.4, 100: 0.4}
on_kw = sum(k * s for k, s in on_mix.items())
on_cost = 0.2 * 4500 + 0.4 * 40000 + 0.4 * cost_point(100)
COST_KW = {"overnight": on_cost / on_kw, "CCS 350 kW": 190000 / 350, "MCS 750 kW": 580.0}
OM = {"overnight": lambda kw: 600 / (on_kw * 8.76 * UTIL["overnight"]),   # EUR per MWh, 600 EUR/point/yr (NPM)
      "CCS 350 kW": lambda kw: 600 / (350 * 8.76 * UTIL["CCS 350 kW"]),
      "MCS 750 kW": lambda kw: 0.03 * COST_KW["MCS 750 kW"] / (8.76 * UTIL["MCS 750 kW"])}
truck_kw, truck_ann = 0.0, 0.0
print("\ntrucks:")
for k in POWER_SHARE:
    kw_per = 1 / (8.76 * UTIL[k])                       # kW installed per MWh/yr charged
    ann = COST_KW[k] * kw_per * crf + OM[k](None)       # EUR per MWh charged
    truck_kw += truck_energy_share[k] * kw_per; truck_ann += truck_energy_share[k] * ann
    print(f"   {k:12s} energy {100 * truck_energy_share[k]:4.0f}%  {COST_KW[k]:5.0f} EUR/kW  {kw_per:.2f} kW per MWh/yr  {ann:5.1f} EUR/MWh")
print(f"   trucks: {truck_kw:.2f} kW per MWh/yr, {truck_ann:.0f} EUR per MWh charged")

# whole land-transport demand: cars, two-wheelers and vans as the car heuristic above [vans assumed like cars];
# buses as truck overnight (depot) charging
car_kw, car_ann = tot["gw"] * 1e3 / (E / 1e3), tot["ann"] * 1e9 / E
bus_kw = 1 / (8.76 * UTIL["overnight"]); bus_ann = COST_KW["overnight"] * bus_kw * crf + OM["overnight"](None)
mix = {"cars and two-wheelers": (car_kw, car_ann), "vans": (car_kw, car_ann), "buses": (bus_kw, bus_ann), "trucks": (truck_kw, truck_ann)}
all_kw = sum(SEG[s] * mix[s][0] for s in SEG); all_ann = sum(SEG[s] * mix[s][1] for s in SEG)
print("\nwhole land-transport demand (shares of road energy):")
for s in SEG:
    print(f"   {s:22s} {100 * SEG[s]:5.1f}%  {mix[s][0]:.2f} kW per MWh/yr  {mix[s][1]:5.0f} EUR/MWh")
print(f"   ALL: {all_kw:.2f} kW per MWh/yr of BEV electricity, {all_ann:.0f} EUR per MWh charged "
      f"({all_ann / 53.19:.2f} EUR per 100 km at the model's EV efficiency, 53.19 x 100 km/MWh)")
