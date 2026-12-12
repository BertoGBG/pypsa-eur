# Endogenous land transport: background data (2026-12-12)

Design under discussion: per-region land-transport service bus (demand in 100 km driven, as today), fed by BEV, ICE and
FCEV links whose shares are model variables but fixed in every hour (driving pattern unchanged); fleet-turnover limit
between horizons; ICE as cost reference; BEV and FCEV carry a premium = vehicle cost difference to ICE (15 years) plus
infrastructure (chargers / hydrogen stations) on their own links, sized by a fixed ratio to the energy they deliver.
Smart charging and V2G stay as in `add_EVs` (they carry no cost in the current model).

## 1. Vehicle cost difference to ICE (technology-data, branch pypsa-eur_AA)

`technology_data_vehicles_2025_2050.csv` (all vehicle, truck and charging rows, 2025-2050). Passenger cars, EUR per car
(Fraunhofer ISE, lifetime 15 years):

| | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---|---|---|---|---|---|
| BEV | 36,226 | 30,961 | 30,626 | 30,292 | 29,959 | 29,624 |
| FCEV | 54,694 | 41,776 | 38,625 | 37,016 | 35,407 | 33,797 |
| ICE | 30,565 | 31,432 | 32,215 | 32,901 | 33,458 | 33,797 |
| BEV - ICE | +5,662 | -472 | -1,589 | -2,609 | -3,499 | -4,173 |
| FCEV - ICE | +24,130 | +10,344 | +6,410 | +4,115 | +1,949 | 0 |

**Decision (2026-12-12): BEV - ICE vehicle cost difference set to zero** (the difference is small from 2030 and the
three cost the same in 2050); the BEV premium is the charging infrastructure only. FCEV keeps its vehicle premium from
technology-data (zero in 2050). Trucks (Danish Energy Agency) are in the CSV.

## 2. Charging infrastructure heuristic (`charging_heuristic.py`)

Charging needs: NOW GmbH / Reiner Lemoine Institut (2024), *Ladeinfrastruktur nach 2025/2030*, Neuauflage 2024
(Germany 2030, reference scenario): energy split by location (Table 06, p. 23), power mix by location (Table 03, p. 14),
energy per public point and day (Table 07, p. 23). Costs per charge point including grid connection: Agora
Verkehrswende (2022), Table 1 (expected 2030 build-out, real 2021 EUR); O&M NPM (2020); home wallbox from
technology-data (1,264 EUR, 2030). Lifetime 15 years and 7 % (Lanz et al. 2022, Nat. Commun. 13:5277).

| Location | Energy share | kW per point | Points (DE 2030) | GW | Annual cost, EUR per MWh charged |
|---|---|---|---|---|---|
| Home | 45.0 % | 11 | 9.96 M | 109.6 | 95 |
| Workplace | 12.7 % | 22 | 0.48 M | 10.5 | 184 |
| Customer car park | 3.7 % | 26 | 83,000 | 2.2 | 140 |
| Kerbside | 15.8 % | 23 | 356,000 | 8.2 | 117 |
| Urban fast hub | 7.5 % | 210 | 22,000 | 4.7 | 102 |
| Motorway fast hub | 15.3 % | 265 | 45,000 | 12.0 | 128 |
| **All** | | | | **147** | **117** |

Checks against the study: 506,000 public points (520,000), 67,500 HPC points (68,000), 27.1 GW public power (23.3-32.4),
2.0 kW public per BEV (1.8; AFIR minimum 1.3). Ratios for the model: **3.9 kW installed per MWh/yr charged (all
locations), 0.72 kW public per MWh/yr**; capital 942 EUR per MWh/yr; **annual cost about 117 EUR per MWh charged**
(about 2.2 ct per km at 53.2 x 100 km/MWh).

Assumptions to vary: share of cars with a home charger (60 %, study 50-70 %); workplace utilisation (27.5 kWh/d, assumed);
discount rate (3 % for private chargers would give about 75 EUR/MWh at home, Lanz et al.); charger lifetime (15 years;
technology-data says 30); the energy split shifts from home to public over time (home ~60 % in the 2020s, below 50 %
after 2030, Lanz et al.).

## 2b. Heavy vehicles and the whole land-transport demand

PyPSA-Eur's land-transport demand is all road transport plus non-electric rail (`build_transport_demand.py`). Road
energy by segment (energy_totals): cars and two-wheelers 62.6 %, vans 11.8 %, buses 5.2 %, **trucks 20.4 %**.

Trucks: ICCT (2025), *Charging infrastructure needs for battery electric trucks in the EU by 2030*: 22-28 GW installed
for 290,000-340,000 BETs; overnight charging 68 % of the power (70 % private depots), public CCS fast 14 %, MCS
ultrafast 15 % (pp. 3, 22-23); overnight chargers 80 % 50/100 kW DC, 20 % 22 kW AC (p. 23); energy-based utilisation
24 % overnight, 15 % public fast/ultrafast (pp. 20-21). Costs: Agora (2022) for 22 kW AC, 50/100 kW DC and 350 kW CCS;
MCS from Ploetz et al. (2025, Fraunhofer ISI, EVS38, Table 1): 2030 hardware 303-437 + installation 85-108 kEUR/MW +
900 kEUR grid connection per 8-MW station, about 500-660 EUR/kW (central 580), O&M 3 %/yr, 15 years.

| Truck charging | Energy share | EUR/kW | kW per MWh/yr | EUR per MWh charged |
|---|---|---|---|---|
| Overnight (depot and public) | 79 % | 635 | 0.48 | 38 |
| CCS 350 kW | 10 % | 543 | 0.76 | 47 |
| MCS 750 kW | 11 % | 580 | 0.76 | 62 |
| **Trucks** | | | **0.54** | **41** |

**Whole land-transport demand** (cars, two-wheelers and vans as the car heuristic, buses as depot charging):
**3.0 kW installed per MWh/yr of BEV electricity and about 97 EUR per MWh charged** (about 1.8 EUR per 100 km). Trucks
and buses are cheap per MWh because their chargers are used far more intensively than home wallboxes.

## 3. Hydrogen refuelling stations (shared by cars and trucks)

Clean Hydrogen Partnership, SRIA KPIs (February 2022), "KPIs for hydrogen refuelling stations": CAPEX in kEUR per kg/day
for 200-1,000 kg/d stations, 700 bar 2-6 / 1.5-4 / 1-3, 350 bar 0.8-3.5 / 0.65-2.5 / 0.5-2 (columns read as state of the
art / 2024 / 2030; the page does not label them unambiguously); maintenance 1 / 0.5 / 0.3 EUR/kg (700 bar). At 80 %
utilisation, 1 kg/day of capacity delivers about 9.7 MWh/yr: 2030 capex 1-3 kEUR per kg/day gives about 100-310 EUR
per MWh/yr, i.e. roughly 20-45 EUR per MWh of hydrogen per year including maintenance (15 years, 7 %). Station
lifetime not given in the KPIs.

## Open

- NREL (2023) 2030 National Charging Network not reachable from here (cross-check of ports per EV).
- Lanz et al. (2022) per-plug costs are in their Supplementary Data 2 (not read).
