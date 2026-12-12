# Endogenous land transport: method, code changes and tests

Review document for the branch `endogenous_land_transport` (option `sector: land_transport_endogenous`, default
`enable: false`). Draft, 12 December 2026. The branch is based on `energy_independency` (upstream master of
November 2026 plus our CDR and industry-heat work); the land-transport changes are self-contained and can be
ported to a clean upstream branch for a pull request, as for endogenous shipping (PR #2317).

## 1. Summary

Today PyPSA-Eur splits land transport between battery-electric (BEV), fuel-cell (FCEV) and combustion (ICE)
vehicles with shares fixed in the configuration for each planning year. With this option the model chooses the
shares, in the same spirit as endogenous shipping:

- **Shares are decisions, fixed in every hour.** Each powertrain is a link that draws its share of the fuel the
  whole fleet would need. A powertrain cannot be used more in some hours and less in others, and no extra vehicles
  are built: the shares of a node add up to one.
- **No vehicle costs.** ICE is the reference. BEV carries the cost of its charging infrastructure, FCEV the
  hydrogen refuelling stations and (optionally) its vehicle premium over ICE from technology-data. The BEV-ICE
  vehicle cost difference is set to zero by decision (it is small after 2030 and zero in 2050).
- **Fleet renewal between a floor and a cap.** The existing fleet enters as vintages by age (ACEA, *Vehicles on
  European roads*, 2024, as in PyPSA-Eur PR #960). Each year at least 4.4 % of the fleet is renewed (**floor**: the
  normal turnover of the vehicle market, about 13 million new cars, a 23-year turnover) and at most 5.3 % (**cap**:
  the highest renewal observed). The model makes room by retiring existing vehicles, paying their **residual
  value** (purchase value depreciated to zero at 23 years): the oldest are retired first and normal turnover is
  practically free, while faster renewal costs more and more, like a scrappage incentive paid by society
  (Section 3.6). A maximum age of 25 years is only a backstop.
- **Smart charging and V2G are kept**, sized with the BEV share exactly as `add_EVs` sizes them with the
  exogenous electric share.
- **Bounds on the zero-emission share** per year (`max_zero_emission_share`, `min_zero_emission_share`) act on
  the total ICE capacity of each node, vintages included.

### 1.1 What comes from where (in short)

| Element | Source | Where in the model |
|---|---|---|
| FCEV vehicle premium | technology-data: FCEV car − ICE car (annuity + FOM) | capital cost of the FCEV powertrain link |
| BEV vehicle premium | **none**: BEV − ICE car set to 0 by decision | — |
| Charging infrastructure **cost**, 97 €/MWh charged | heuristic (Section 4.2): NOW/RLI charger siting and power mix, Agora per-point costs, ICCT and Plötz for trucks; only the home wallbox cost is from technology-data | capital cost of the BEV charger link, scaled so the total is 97 € per MWh of BEV electricity whatever the charger size |
| Charger **power** | `add_EVs` sizing (number of cars × 11 kW at full share), not the heuristic's 3.0 kW per MWh/yr; in the runs this gives 3.25–3.33 kW per MWh/yr, within about 10 % of the heuristic | ratio constraint: charger capacity = fixed ratio × BEV share, on the charging link |
| H2 refuelling stations | Clean Hydrogen Partnership KPIs (capex, maintenance); lifetime and compression electricity assumed | own link between the H2 bus and the FCEV link |
| Fleet renewal | existing fleet by age (ACEA, as PR #960); floor 4.4 %/yr and cap 5.3 %/yr from Eurostat registrations and stocks of cars, vans and trucks, weighted by road energy; residual value from technology-data vehicle prices | new vehicles per horizon between the floor and the cap; existing vehicles retired at their residual value (oldest first); maximum age 25 y as backstop |
| Zero-emission bounds | config, per year | bounds on the total ICE share of each node |

The cost of each powertrain: BEV pays its charging infrastructure; FCEV pays the H2 stations and its vehicle premium
(not the EV chargers); ICE pays nothing.

![Concept](figures/lte_concept.png)

*Figure 1. A: today, one fixed load per powertrain. B: with the option, per node; yellow and pink boxes carry the
infrastructure cost; ICE vintages are fixed links that retire with their lifetime.*

## 2. Design decisions (agreed 12 December 2026)

| Topic | Decision | Why |
|---|---|---|
| Vehicle costs | none; ICE is the reference | avoid placeholder vehicle costs (the August 2026 design used them as marginal costs and was dropped) |
| BEV-ICE vehicle difference | 0 | −0.5 k€/car in 2030 to −4.2 k€ in 2050 (technology-data, Fraunhofer ISE): small, and equal in 2050 |
| FCEV premium | from technology-data, option `fcev_vehicle_premium` | +10.3 k€/car in 2030, 0 in 2050 |
| Hourly behaviour | shares fixed in every snapshot | with no vehicle cost an hourly choice would build an unlimited fleet and use the cheapest car each hour |
| Charging infrastructure | annual cost per MWh charged, on the BEV charger | literature-based heuristic for the whole land-transport demand, trucks included (Section 4.2) |
| H2 stations | own link, shared by cars and trucks | capex, maintenance and compression electricity (Section 4.3) |
| Smart charging, V2G | kept, sized with the BEV share | unchanged behaviour of `add_EVs` |
| Fleet renewal | PR #960's vintages and ages, with renewal between a floor (normal turnover) and a cap (vehicle market), and retirement at the residual value | an age limit drives sales in waves wherever it is set (Figure 3B): the model only buys vehicles when old ones are forced out, and the ACEA ages are lumpy |

## 3. Formulation

### 3.1 Demand and powertrains

The demand is unchanged: `p_set` of `build_transport_demand`, in 100 km driven per node and hour, for all road
transport plus non-electric rail (road energy: cars and two-wheelers 62.6 %, vans 11.8 %, buses 5.2 %, trucks
20.4 %). The fuel the whole fleet of node *i* would need with powertrain *k* is

```
F_k,i(t) = D_i(t) / η_k,i(t)                    [MWh per hour]
```

with the temperature-corrected efficiencies of PyPSA-Eur (`get_temp_efficency`; EV 53.19, FCEV 30.003, ICE 16.07
×100 km/MWh; for BEV the charging demand is smoothed over three hours as in `add_EVs`).

### 3.2 Shares fixed in every hour

Each powertrain is a link from its energy carrier into the node's *land transport* bus with

```
p_min_pu = p_max_pu = F_k,i(t) / max_t F_k,i      efficiency = 0      p_nom_extendable = True
```

so it draws `p_k,i(t) = p_nom_k,i · F_k,i(t) / max F_k,i` in every snapshot: a fixed fraction of the full-fleet
profile. That fraction is the share of the powertrain,

```
s_k,i = p_nom_k,i / max_t F_k,i                 (column lt_peak = max_t F_k,i)
```

and the shares of a node, new links and existing vintages, add up to one (constraint in `solve_network`):

```
Σ_k  p_nom_k,i / lt_peak_k,i  =  1 − Σ_vintages p_nom / lt_peak
```

The kilometres driven by powertrain *k* are `s_k,i · D_i(t)`; together they are exactly the demand, in every hour
and at every node, whatever the shares. The land-transport bus has no load: all links into it have efficiency 0;
it only groups the powertrains of a node.

### 3.3 Why fuel profiles and not a demand bus in kilometres

In short: each car type is modelled as *a share of the fuel the whole fleet would need*, not as *a machine that
turns fuel into kilometres*. The second would be more intuitive, but it breaks when PyPSA-Eur averages time.

**The intuitive version (not used).** Each node has a bus with the driving demand in kilometres, `D(t)`. Each car
type is a link that turns fuel into kilometres with its efficiency `η(t)`, which changes with temperature (EVs use
more energy in winter). To keep the shares fixed in every hour, each link draws fuel along a fixed profile,
`share · D(t) / η(t)`. Hour by hour this works: fuel × efficiency = share × `D`, and the shares cover the demand.

**What goes wrong.** PyPSA-Eur does not solve all 8,760 hours: after the network is built it averages every time
series over blocks of hours (two weeks in the test runs, 3 hours in production), and it averages each series on its
own. The demand, the fuel profile and the efficiency each get their own average, and average fuel × average
efficiency is not the average demand. Two hours, one car type:

| | Hour 1 | Hour 2 | Average |
|---|---|---|---|
| Demand (km) | 1 | 1 | 1 |
| Efficiency (km per MWh) | 1 | 2 | 1.5 |
| Fuel drawn (MWh) | 1 | 0.5 | 0.75 |
| km delivered = fuel × efficiency | 1 | 1 | **0.75 × 1.5 = 1.125** |

Hour by hour the demand is met; after averaging the link delivers 12.5 % too many kilometres. The fuel profile is
fixed (`p_min_pu = p_max_pu`), so the model cannot correct it, and the error differs by car type and by block: no
choice of shares balances every block, and the model is infeasible.

**What this branch does.** There is no kilometre balance. Each car type draws its share of the fuel the whole fleet
would need if it were all of that type, `share · D(t) / η(t)`, computed hour by hour before any averaging: one time
series per link, which averaging treats exactly like any load. One constraint on the capacities says that the shares
add up to one; it contains no time series, so averaging does not touch it. The kilometres are implicit: car type `k`
drives `share_k · D(t)`, and together they always cover the demand. This is what today's exogenous PyPSA-Eur already
does with its loads *land transport EV*, *land transport fuel cell* and *land transport oil* (fixed share ×
`D / η`); the branch only turns the shares into decisions.

![Time averaging](figures/lte_time_averaging.png)

*Figure 2. The same effect over a synthetic year with the PyPSA-Eur temperature correction, averaged over two-week
blocks. A: with a kilometre bus, the kilometres delivered differ from the demand by −0.37 % to +0.24 % depending on
season and car type. B: small, but with fixed profiles and an exact balance any difference makes the model
infeasible; with fuel profiles (this branch) the balance is exact by construction.*

### 3.4 Costs

ICE carries no cost. Relative to it:

- **BEV: charging infrastructure** as capital cost of the BEV charger. The heuristic gives an annual cost per MWh
  charged, `c = 97 €/MWh` (`charging_infrastructure_cost`, Section 4.2). The charger of node *i* is sized as in
  `add_EVs` (`number_cars × bev_charge_rate` at full share), so its capital cost per MW is
  `c · E_BEV,i / P_charger,i · nyears`, with `E_BEV,i` the BEV electricity per year at full share: at any share the
  charger costs `c` per MWh of BEV electricity. The heuristic's installed power (3.0 kW per MWh/yr) is not imposed;
  the `add_EVs` sizing gives 3.25–3.33 kW per MWh/yr in the test runs, consistent with it.
- **FCEV:** the vehicle premium `max(capital_cost(FCEV car) − capital_cost(ICE car), 0)` per car and year
  (technology-data rows *Hydrogen fuel cell (passenger cars)* and *Liquid fuels ICE (passenger cars)*, annuity
  plus FOM), times the number of cars, per MW of FCEV link at full share; and the **refuelling station** link from
  the H2 bus to a node's *H2 refuelling* bus: capital cost from `h2_station_capex` (€ per kg/day), annuity at
  `discount_rate` over `h2_station_lifetime`, marginal cost `h2_station_maintenance` (€/kg), and
  `h2_station_electricity` MWh_el per MWh_H2 drawn from the node (bus2).
- **Smart charging and V2G** carry no cost, as in `add_EVs`.

### 3.5 Charger, EV battery and V2G with the BEV share

`add_EVs` sizes the charger, the EV battery store (`bev_dsm`) and V2G with the electric share. Here they are
extendable and tied to the new BEV link of the same node by fixed ratios (column `lt_ratio`, constraint in
`solve_network`):

```
p_nom(charger) = lt_ratio · p_nom(BEV),   lt_ratio = number_cars · bev_charge_rate / lt_peak(BEV)
e_nom(EV battery store) = lt_ratio · p_nom(BEV),   lt_ratio = number_cars · bev_energy · bev_dsm_availability / lt_peak(BEV)
p_nom(V2G) = lt_ratio · p_nom(BEV),   lt_ratio = number_cars · bev_charge_rate · bev_dsm_availability / lt_peak(BEV)
```

At a BEV share `s` this gives exactly the capacities of `add_EVs` at electric share `s`. Charger, store and V2G
have the vehicle lifetime and retire with the BEV cohort they belong to.

### 3.6 Fleet renewal: a floor, a cap and the residual value

![Fleet turnover](figures/lte_turnover.png)

*Figure 3. A: the fleet of 2025 by build year, from the ACEA age shares processed as in PR #960 (all cars older than
10 years spread over 2005-2012, hence 43 % in 2005-09). B: if vehicles can only leave at a maximum age, the new
vehicles of a horizon equal the vehicles reaching that age: with 15 years (PR #960) the cars older than 15 are
replaced at once in the base year and their replacement retires again in 2040 (56 % of the fleet in one horizon);
with 20 years the waves fall in 2030 and 2050; moving the limit only moves the wave. Bars above 17 million new cars
per year are turnover the market has never delivered. C: this branch: renewal between a floor of 4.4 %/yr (normal
turnover, 22 % per horizon, met by retiring the oldest, practically fully depreciated vehicles) and a cap of 5.3 %/yr
(26.5 % per horizon; the band above the floor costs the residual value of the younger vehicles retired). Green: the
zero-emission share if all new vehicles are zero-emission, at the floor and at the cap.*

**Why a renewal band.** With no vehicle costs and no wear, the model buys new vehicles only when old ones are forced
out. An age limit therefore turns the age structure into sales: PR #960's lumpy ACEA ages (43 % of the fleet built
in 2005-09) produce waves of 40-56 % of the fleet in one horizon wherever the limit is set (Figure 3B), while the
real market is stable. The renewal band reproduces the market instead:

| Fleet renewal per year | Cars | Vans ≤ 3.5 t | Trucks > 3.5 t | Road fleet, energy-weighted |
|---|---|---|---|---|
| normal, 2023-2024 (floor) | 4.4 % (13.3 M of 305 M) | 5.2-5.5 % | 3.7-4.4 % | **4.4 %** (23-year turnover) |
| highest observed (cap) | 5.6 % (2019, 16.2 M) | 5.8 % (2019) | 4.4 % (2024) | **5.3 %** (19 years) |

Sources: Eurostat `road_eqr_carpda`, `road_eqs_carage` (cars), `road_eqr_lormot`, `road_eqs_lormot` (vans, trucks),
the 34 model countries including the UK; weights = road energy (cars and two-wheelers 62.6 %, vans 11.8 %, buses
5.2 %, trucks 20.4 %); buses assumed to renew like trucks (no Eurostat table). The floor's 23-year turnover matches
the observed average car age of 11.9 years (ACEA): in a stable fleet the average age is about half the turnover
time. The rates are shares of the fleet, so they apply to the whole land-transport demand without counting vehicles.

**Cost of retiring a vehicle: its residual value, a cost to society.** A retired vehicle still had a value; the model
pays it: purchase value of its powertrain (technology-data investment, e.g. 31,432 EUR for an ICE passenger car in
2030) depreciated linearly to zero at `residual_value_life` = 23 years (the floor's turnover; a cohort's age is that of
its mean build year, half a horizon before its label), times the number of
cars per MW of the link, spread over the years of the horizon. Vehicles of 23 years or more are free to retire; a
5-year-old car costs 78 % of its price. The LP retires the cheapest, i.e. the oldest, cohorts first: the floor is
met with old, practically depreciated vehicles (normal scrappage, almost free), and renewal above the floor
retires progressively younger vehicles at a rising cost, the cost of a scrappage incentive that compensates owners
for the value of their cars before retirement. A fixed value per retired vehicle (a flat incentive) can be set
instead via `early_retirement_cost`. Retired vehicles' purchase cost is sunk and not counted again.

- **Maximum age (backstop).** All powertrain links, chargers, EV battery stores and V2G have `vehicle_lifetime`
  (25 years): vintages leave at the latest when `build_year + vehicle_lifetime ≤ year`.
- **Existing fleet.** In the base year `add_existing_land_transport` splits the base-year ICE capacity (the ICE
  maximum allowed by the zero-emission bounds) by build year with the shares of `car_ages_file` (ACEA 2024, the
  same report and processing as PR #960, Section 4.4), groups build years as the PR does (`y // 5 * 5 + 4`, capped
  at the year before the base year) and adds each group as a fixed link (`p_nom_extendable = False`) with the
  driving profile and lifetime. Groups older than the maximum age are left out; with 25 years and the ACEA data
  (nothing older than 2005) none is, so the base year has no artificial replacement cohort. The base-year fleet is
  fixed in the base year.
- **Carry-over.** `add_brownfield` copies the previous horizon's links (static data, the `lt_*` columns and the
  time series) as fixed capacities and removes those with `build_year + lifetime ≤ year`. Then
  `set_land_transport_retirement` makes every carried-over cohort retirable: its capacity becomes a variable between
  0 and its existing capacity (no capital cost: sunk), and its residual value per MW and year (`lt_retire_now`)
  enters the objective in solve_network through a retired-capacity variable. Retired capacity is gone in the next
  horizon. Vintages that are kept drive their fixed profile.
- **Renewal band.** In each horizon after the first, the new powertrain links of a node renew between
  `min(renewal_min × years, 1 − non-retirable cohorts)` and `max(renewal_max × years, cohorts that reached the
  maximum age)` of its fleet (`add_land_transport_renewal`), as shares of each node's fleet.
- **Zero-emission bounds.** `1 − zev_max ≤ Σ s_ICE,i ≤ 1 − zev_min` on the total ICE capacity of a node (new link
  plus kept cohorts), a constraint in solve_network (`add_land_transport_ice_constraints`), since existing ICE
  capacity is now a variable.

The consequence: the fleet renews smoothly at 22-26.5 % per horizon; the zero-emission share can grow by at most
that, and faster than the floor only if the savings exceed the residual value of the extra vehicles retired.

## 4. Data and sources

### 4.1 Vehicles (technology-data, branch `pypsa-eur_AA`)

`technology_data_vehicles_2025_2050.csv` holds all vehicle, truck and charging rows 2025-2050. Passenger cars,
€ per car (Fraunhofer ISE, lifetime 15 years):

| | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---|---|---|---|---|---|
| BEV | 36,226 | 30,961 | 30,626 | 30,292 | 29,959 | 29,624 |
| FCEV | 54,694 | 41,776 | 38,625 | 37,016 | 35,407 | 33,797 |
| ICE | 30,565 | 31,432 | 32,215 | 32,901 | 33,458 | 33,797 |
| BEV − ICE (set to 0) | +5,662 | −472 | −1,589 | −2,609 | −3,499 | −4,173 |
| FCEV − ICE (used) | +24,130 | +10,344 | +6,410 | +4,115 | +1,949 | 0 |

### 4.2 Charging infrastructure (`charging_heuristic.py`)

**Cars.** NOW GmbH / Reiner Lemoine Institut (2024), *Ladeinfrastruktur nach 2025/2030*, reference scenario for
Germany 2030: energy by location (Table 06, p. 23), power mix by location (Table 03, p. 14), energy per public
point and day (Table 07, p. 23). Costs per charge point including grid connection: Agora Verkehrswende (2022),
Table 1 (2030 build-out); O&M NPM (2020); home wallbox from technology-data (1,264 €, 2030). Lifetime 15 years and
7 % (Lanz et al. 2022, *Nat. Commun.* 13:5277).

| Location | Energy share | kW per point | Annual cost, € per MWh charged |
|---|---|---|---|
| Home | 45.0 % | 11 | 95 |
| Workplace | 12.7 % | 22 | 184 |
| Customer car park | 3.7 % | 26 | 140 |
| Kerbside | 15.8 % | 23 | 117 |
| Urban fast hub | 7.5 % | 210 | 102 |
| Motorway fast hub | 15.3 % | 265 | 128 |
| **Cars** | | | **117** (3.9 kW per MWh/yr) |

Checks against the study: 506,000 public points (study 520,000), 67,500 HPC points (68,000), 27.1 GW public power
(23.3-32.4 GW), 2.0 kW public per BEV (1.8).

**Trucks.** ICCT (2025), *Charging infrastructure needs for battery electric trucks in the EU by 2030*: overnight
charging 68 % of the power, public CCS 14 %, MCS 15 % (pp. 3, 22-23); utilisation 24 % overnight, 15 % public
(pp. 20-21). MCS cost from Plötz et al. (2025, Fraunhofer ISI, EVS38, Table 1): about 580 €/kW incl. grid
connection.

| Truck charging | Energy share | € per kW | € per MWh charged |
|---|---|---|---|
| Overnight (depot and public) | 79 % | 635 | 38 |
| CCS 350 kW | 10 % | 543 | 47 |
| MCS 750 kW | 11 % | 580 | 62 |
| **Trucks** | | | **41** (0.54 kW per MWh/yr) |

**Whole land-transport demand** (cars, two-wheelers and vans as cars; buses as depot charging; road-energy
weights of Section 3.1): **3.0 kW installed per MWh/yr and 97 € per MWh charged** (1.8 € per 100 km).

**Formula** (`charging_heuristic.py`). For each car charging location *l* with energy share `e_l` of the energy
charged `E`:

```
points_home  = 0.6 × (BEV + PHEV fleet)                     [one wallbox per car with a home charger]
points_l     = e_l · E / (kWh per point and day_l × 365)     [other locations, NOW/RLI Table 07]
cost_l       = points_l · (capex_l · CRF + O&M_l) / (e_l · E) [€ per MWh charged at l]
c_cars       = Σ_l e_l · cost_l                               (= 117 €/MWh)
CRF          = r / (1 − (1 + r)^−n) = 0.110   (r = 7 %, n = 15 years)
```

with `capex_l` the Agora cost per point of the location's power mix (interpolated between the 11, 50, 150 and
350 kW classes) and `O&M_l` 250 €/point/yr up to 22 kW, 600 €/point/yr above. Trucks per kW of charger:
`cost = €/kW · kW per MWh/yr · CRF + O&M`, with `kW per MWh/yr = 1 / (8.76 · utilisation)` (= 41 €/MWh). The whole
demand is the road-energy-weighted mean: cars, two-wheelers and vans at the car value, buses at depot charging,
trucks at the truck value.

**Why not the charger rows of technology-data.** technology-data's charging rows (Fraunhofer ISE 2020, *Wege zu
einem klimaneutralen Energiesystem*, Anhang Table 8, p. 12; English appendix Table 13, p. 19) are costs per
charging column (€/Ladesäule; 2030: slow 1,005 €, fast 448,894 €, hydrogen 1,787,894 €, in the study's money,
× 1.258 in technology-data), with no power rating, number of points or energy delivered, so they cannot be
turned into € per MWh without exactly the siting and utilisation assumptions above. The only footnote: no extra
cost for hybrid drivetrains. The truck charger rows are not usable (slow: 0 / 93,459 / 0 / 1,451,905 / 0 ...;
fast: all zero). The heuristic uses the slow row (the home wallbox) only.

**Distribution grid: already in the model, no multiplier.** With PyPSA-Eur's `electricity_distribution_grid: true`
(default, and in the test runs), the BEV charger draws from the node's low-voltage bus and V2G feeds into it; the
low-voltage bus is supplied through the *electricity distribution grid* link (about 31,700 €/MW/yr in 2050),
sized by its peak flow (1,397 GW in `lte_endogenous` 2050). Distribution reinforcement for charging is therefore
paid endogenously, and smart charging and V2G reduce it. The 97 €/MWh covers the chargers and their grid
connection (Agora costs include it); a multiplier for distribution expansion would count it twice. For a
sensitivity on charging costs, change `charging_infrastructure_cost`. The H2 stations draw their electricity at the
high-voltage node.

### 4.3 Hydrogen refuelling stations

Clean Hydrogen Partnership, SRIA KPIs (2022), *KPIs for hydrogen refuelling stations*: 2030 capex 1-3 k€ per kg/day
(700 bar, 200-1,000 kg/d stations), maintenance 0.3 €/kg. Defaults: `h2_station_capex` 2,000 € per kg/day
(central value), `h2_station_maintenance` 0.3 €/kg, 15 years, 7 %. That is 1.44 M€ per MW of H2 throughput,
158 k€/MW/yr, i.e. 23 €/MWh at 80 % utilisation plus 9 €/MWh maintenance. `h2_station_lifetime` (15 years) is not
in the KPIs (assumption). `h2_station_electricity` = 0.09 MWh_el/MWh_H2, i.e. about 3 kWh per kg for compression
and pre-cooling, is an **assumption** to be sourced.

### 4.4 Existing fleet by age

ACEA (February 2024), *Vehicles on European roads*, tables *Cars by age* (p. 11) and *Trucks by age* (p. 13), the
report PR #960 downloads. `build_existing_vehicle_ages.py` reads the tables with PyMuPDF (PR #960 uses tabula,
which needs Java) and applies the PR's processing: five-year totals spread over their years (`distirbute_cars`),
shares of the total, missing countries filled with the mean, the ">10 years" class spread over earlier years
(`distribute_older_ages`). Output `car_ages.csv` (29 countries) and `truck_ages.csv` (28), in the PR's format.
Checked: Austria and Czechia equal the report, shares sum to one per country. The model uses `car_ages.csv` for the
whole land-transport fleet (cars carry most of the demand); countries not in the report get the mean.

## 5. Code changes

![Code map](figures/lte_code_map.png)

*Figure 4. Where the changes sit in the workflow and what each step writes or enforces.*

| File | Function (line) | Change |
|---|---|---|
| `scripts/prepare_sector_network.py` | `add_land_transport` (3854) | with `enable: true` calls `_add_land_transport_endogenous` (3920) and returns; the exogenous path is untouched |
| | `_land_transport_fixed_profile` (3987) | full-fleet fuel profile `F/max F` and its peak |
| | `_set_lt_ratio` (4003) | writes the `lt_ratio` column |
| | `_add_land_transport_endogenous` (4017) | buses, powertrain links, charger, EV battery store, V2G, H2 station, oil supply, columns `lt_peak`, `lt_ratio`, `lt_ice_min`, `lt_ice_max`, `lt_renew_min`, `lt_renew_max`, `lt_price`, `lt_value_life` / `lt_retire_value` |
| `scripts/_helpers.py` | `set_land_transport_retirement` (1110) | after the carry-over: existing cohorts retirable with their cost of the horizon, market cap of the horizon on the new links |
| `scripts/add_existing_baseyear.py` | `add_existing_land_transport` (1136), call at the end of `main` (1293) | ICE vintages by age in the base year, added after the heating capacities |
| `scripts/add_brownfield.py` | threshold exemption (147), call of `set_land_transport_retirement` (565) | land-transport assets carried over at any size; early retirement and market cap of the horizon |
| `scripts/solve_network.py` | `add_land_transport_share_constraints` (1060), `add_land_transport_ice_constraints` (1092), `add_land_transport_renewal` (1123), `add_land_transport_retirement_cost`, `add_land_transport_ratio_constraints`, calls in `extra_functionality` | shares add up to one; zero-emission bounds on total ICE; renewal floor and cap; residual value of retired cohorts in the objective; charger, store, V2G tied to the new BEV link |
| `config/config.default.yaml` | `sector: land_transport_endogenous` (954) | options, default off |
| `scripts/lib/validation/config/sector.py` | `_LandTransportEndogenousConfig` (378) | schema; `config/schema.default.json` regenerated |
| `config/plotting.default.yaml`, `lib/validation/config/plotting.py` | | colours *land transport*, *land transport ICE*, *H2 refuelling* |

### 5.1 Options

| Option | Default | Meaning |
|---|---|---|
| `enable` | `false` | switch the endogenous formulation on |
| `electric`, `fuel_cell`, `ice` | `true` | which powertrains the model may choose |
| `max_zero_emission_share` | 2020: 0, 2025: 0.05, 2030+: 1 | upper bound on BEV + FCEV share |
| `min_zero_emission_share` | 2025: 0.05, else 0 | lower bound on BEV + FCEV share |
| `vehicle_lifetime` | 25 | maximum age (backstop), years, vehicles and their charger, EV battery, V2G |
| `renewal_min` | 0.044 | floor: fleet renewal per year (normal turnover, ~13 M cars/yr) |
| `renewal_max` | 0.053 | cap: fleet renewal per year (highest observed) |
| `early_retirement` | `true` | existing cohorts may retire before the maximum age (from the second horizon); needed for the floor |
| `early_retirement_cost` | `residual_value` | purchase value depreciated to zero at `residual_value_life`; or a fixed value per vehicle |
| `residual_value_life` | 23 | years to zero residual value (the floor's turnover) |
| `car_ages_file` | `""` | age shares of the existing fleet (PR #960 format); empty = uniform over the lifetime |
| `charging_infrastructure_cost` | 97.0 | € per MWh of BEV electricity per year |
| `fcev_vehicle_premium` | `true` | FCEV − ICE vehicle cost from technology-data |
| `h2_station_capex`, `_lifetime`, `_maintenance`, `_electricity` | 2000, 15, 0.3, 0.09 | € per kg/day, years, € per kg, MWh_el per MWh_H2 |
| `discount_rate` | 0.07 | for the H2 station and vehicle annuities |

### 5.2 New columns

| Column | On | Meaning | Used by |
|---|---|---|---|
| `lt_peak` | powertrain links (new and vintages) | capacity at a share of one, `max F` | share constraint |
| `lt_lifetime` | powertrain links | vehicle lifetime (information) | — |
| `lt_ratio` | charger, V2G links; EV battery stores | capacity per MW of BEV link | ratio constraint |
| `lt_ice_min`, `lt_ice_max` | new ICE link | bounds on the total ICE capacity of the node | `add_land_transport_ice_constraints` |
| `lt_renew_min`, `lt_renew_max` | powertrain links | renewal floor and cap, share of the fleet per year | `set_land_transport_retirement` |
| `lt_renew_min_share`, `lt_renew_max_share` | new powertrain links | floor and cap of the horizon (rate × years) | `add_land_transport_renewal` |
| `lt_price`, `lt_value_life` / `lt_retire_value` | powertrain links | purchase value per MW and years to zero value / fixed value per MW | `set_land_transport_retirement` |
| `lt_retire_now` | retirable cohorts | residual value per MW and year in this horizon | `add_land_transport_retirement_cost` |

### 5.3 Key code

Share constraint (`solve_network.py`):

```python
pt = n.links[n.links.lt_peak.notna() & (n.links.lt_peak > 0)]
ext = pt[pt.p_nom_extendable]
fixed = (pt.loc[~pt.p_nom_extendable, "p_nom"] / pt.loc[~pt.p_nom_extendable, "lt_peak"]).groupby(
    pt.loc[~pt.p_nom_extendable, "bus1"]).sum()
for bus, links in ext.groupby("bus1"):
    lhs = sum(p_nom.loc[name] / links.at[name, "lt_peak"] for name in links.index)
    n.model.add_constraints(lhs == 1.0 - float(fixed.get(bus, 0.0)), name=f"Link-lt_share-{bus}")
```

Powertrain link (`prepare_sector_network.py`, inside `_add_land_transport_endogenous`):

```python
profile, peak = _land_transport_fixed_profile(p_set, efficiency)   # F / max F, max F
peak = peak.loc[nodes]
n.add("Link", nodes + f" {name}", bus0=bus0, bus1=nodes + " land transport", carrier=carrier,
      efficiency=0.0, p_min_pu=profile_nodes, p_max_pu=profile_nodes, p_nom_extendable=True,
      lifetime=vehicle_lifetime, **kwargs)
```

## 6. Tests

GenomeDK, 50 nodes, 336-h averaging (27 snapshots), myopic 2025-2050, based on the v10 slow reference case
`ui_slow` of the energy-independence paper (`config/test_ei/scenarios_lte.yaml`):

- **`lte_regression`**: the new mechanism with the zero-emission share pinned to the slow path
  (min = max = 0.05, 0.2, 0.45, 0.7, 0.85, 1), no fuel cells, charging infrastructure cost 0. Should reproduce
  `ui_slow` as far as fleet turnover allows.
- **`lte_endogenous`**: free choice from 2030 (defaults).

Launch: `cluster/run_snakemake_lte_local.sh` (one SLURM allocation, local execution). Checks:
`cluster/lte_check.py` (system totals) and `cluster/lte_nodes.py` (shares, existing ICE and bounds per node).

**Bugs found by the tests and fixed:**

1. ICE vintages were added without the powertrain efficiency 0 (PyPSA default 1): the land-transport bus could not
   balance and the 2025 solve was infeasible (fixed in `d6ba86ea`).
2. Per-node peaks were written with `.values` in the order of `p_set`, which differs from `spatial.nodes`: the
   zero-emission bounds, charger/store/V2G ratios and FCEV premium went to the wrong nodes (GB4 was held at 64.5 %
   ICE in 2025 instead of 95 %). The demand itself was always right: each link takes its profile and peak by node
   name. Fixed in `ffe60df2` by reindexing every per-node series to `nodes`.
3. Upstream `add_heating_capacities_installed_before_baseyear` removes **every** link whose name contains a heating
   grouping year and whose capacity is below `existing_capacities: threshold_capacity` (10 MW): small vehicle
   vintages such as `GB4 0AC land transport ICE-2019` were deleted after the bounds had counted them. The brownfield
   threshold (same 10 MW) would likewise drop small cohorts between horizons. Fixed in `b538a6af`: the vintages are
   added last, and land-transport assets are carried over at any size.

### 6.1 Results of the previous design (job 12695516: maximum age 20 y, cap raised to the vehicles reaching it, retirement at the annuity); results of the renewal band follow from the v11 runs

Defaults: maximum age 20 years, market cap 17 million new vehicles per year (27.8 % of the fleet per horizon),
early retirement at the remaining value. Three scenarios on the v10 basis (50 nodes, 336 h): `lte_endogenous`
(unlimited imports, free choice), `lte_early` (independence 2036, the v10 `early_fast` case with endogenous land
transport instead of the fast transport path) and `lte_regression` (zero-emission share pinned to the slow path).
`lte_endogenous` and `lte_early` solve all six horizons; `lte_regression` is infeasible in 2050 (below).

![Results](figures/lte_results.png)

*Figure 5. Powertrain shares weighted by distance driven, with the zero-emission share of the paper's fast and slow
paths; hatched: vehicles retired early in the horizon.*

| Zero-emission share | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---|---|---|---|---|---|
| paper slow path | 5 % | 20 % | 45 % | 70 % | 85 % | 100 % |
| paper fast path | 5 % | 28 % | 61 % | 89 % | 100 % | 100 % |
| `lte_endogenous` | 5 % | 37 % | 57 % | 81 % | 92 % | 100 % |
| `lte_early` | 5 % | 44 % | 65 % | 89 % | 100 % | 100 % |
| `lte_regression` | 5 % | 20 % | 45 % | 70 % | 85 % | infeasible |

| New vehicles (share of fleet) / early retirement | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---|---|---|---|---|
| new vehicles, `lte_endogenous` and `lte_early` | 39.5 % | 20.5 % | 23.8 % | 16.1 % | 39.5 % |
| market cap of the horizon | 27.8 % (raised to the 39.5 % reaching 20 y) | 27.8 % | 27.8 % | 27.8 % | 27.8 % (raised) |
| retired early, `lte_endogenous` and `lte_early` | 0 | 0 | 0 | 0 | 0 |
| retired early, `lte_regression` | 0.1 % | 5.0 % | 7.4 % | 7.9 % | — |
| early-retirement cost, `lte_regression` (bn€/yr) | 0.8 | 46.5 | 77.2 | 88.8 | — |

| Land-transport oil, TWh | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---|---|---|---|---|---|
| `lte_endogenous` | 3,097 | 2,063 | 1,393 | 618 | 255 | 0 |
| `lte_early` | 3,097 | 1,821 | 1,151 | 376 | 13 | 0 |

- **With free choice, early retirement is never used.** Scrapping a working car costs its annuity (about 3,450 €
  per ICE car and year in 2030), more than the fuel and system savings of replacing it with a BEV. The fleet renews
  as vehicles reach 20 years, and practically every replacement is a BEV. Even with independence by 2036
  (`lte_early`) the model keeps the remaining ICE cars (35 % in 2035, 12 % in 2040) and supplies them with domestic
  liquid fuels rather than scrapping them early.
- **The pace is set by the age structure, not by the market cap.** In 2030 the 2005-09 cohort (40 % of the fleet in
  the ACEA data processed as in PR #960) reaches 20 years; the cap is raised to that and the zero-emission share
  jumps to 37-44 %. Afterwards renewal is 16-24 % per horizon, below the cap: the cap does not bind. The 2030 cohort
  retires again in 2050 (39.5 % new vehicles).
- **Independence pulls BEVs forward in 2030** (44 % vs 37 %): with unlimited imports the model still buys some new
  ICE cars in 2030, with independence ahead it buys none.
- **A pinned path is expensive:** to follow the slow path, `lte_regression` retires 5-8 % of the fleet early per
  horizon, at 47-89 bn€/yr. In 2050 it is infeasible: the pinned 100 % needs every remaining ICE car retired, but the
  2030 cohort reaching 20 years already fills the market cap of the horizon.
- **System costs** of this test are not reported: in this run the objective contained the retirement term without
  its constant part; fixed in `25327edc` (the retired capacity is now its own variable with a positive cost, so the
  objective is again the total system cost).

The earlier test (job 12681965: maximum age 15 years, no early retirement, no cap) reproduced the old exogenous
model in 2025 (526.93 vs 526.90 bn€) and showed the turnover waves of Figure 3B.

## 7. Points for review

1. **Renewal band instead of an age limit.** The floor and cap are road-energy-weighted rates; buses are assumed to
   renew like trucks. The same European rates apply to every node (national rates differ: old fleets such as
   Poland's renew more slowly).
2. **Residual value.** Linear depreciation to zero at 23 years, from technology-data passenger-car prices for all
   vehicles (trucks priced as cars). Retired BEV cohorts keep their chargers, EV batteries and V2G (sunk). A fixed
   value per vehicle (a flat scrappage incentive) is available.
2b. **Single representative buyer.** With equal vehicle costs and a linear model, the cheapest powertrain takes all
   new sales (in practice BEVs); a market split would need heterogeneous costs, e.g. charging costs rising with the
   BEV share (home charging first, public and fast charging later).
2c. **Charging peaks.** The charger is sized as in `add_EVs` (11 kW per car at full share) and may charge 80-95 % of
   the cars at once (`bev_avail_mean`, `bev_avail_max`): about 29 times the average BEV demand. The brakes are the
   EV battery store (50 % of the batteries, 80 % charged at 7 am) and the cost of the distribution grid. Standard
   PyPSA-Eur behaviour, invisible at 336 h; to be checked in the first 3-hourly production run.
3. **Car ages for the whole fleet.** Trucks are 20 % of road energy and have a different age structure
   (`truck_ages.csv` exists). Splitting trucks would need a separate demand, which PyPSA-Eur does not have.
4. **ACEA data end in 2022**; 2023-2024 registrations are missing from the age shares (they fall to the new 2025
   link).
5. **Charger lifetime** 15 years (Lanz et al.); technology-data says 30 for its charging rows.
6. **`h2_station_electricity`** (0.09 MWh_el/MWh_H2) and `h2_station_lifetime` are assumptions.
7. **Efficiency-0 links.** Statistics and energy balances show fuel consumption of the powertrain links with no
   output; plots of the land-transport bus are empty by design.
8. **Share constraint per node** is built in a Python loop (50 nodes: negligible; check at high resolution).
9. **The number of cars** sizes chargers, EV batteries and V2G as in `add_EVs`, although the demand includes trucks
   and buses (existing PyPSA-Eur simplification).
10. **Cost data cache.** The cached technology-data costs used by the runs (`.snakemake/storage`) are older than
    the local clone (89 rows missing; vehicle rows identical); refresh before production runs.

## 8. Reproduce

```bash
# figures of this document
/opt/anaconda3/bin/python text_docs/land_transport_endogenous/make_lte_figures.py
# PDF
/opt/anaconda3/bin/python text_docs/land_transport_endogenous/build_method_pdf.py
# vehicle ages (ACEA PDF as input, not committed)
python3 text_docs/land_transport_endogenous/build_existing_vehicle_ages.py ACEA-Report-Vehicles-on-European-roads.pdf text_docs/land_transport_endogenous
# charging heuristic
python3 text_docs/land_transport_endogenous/charging_heuristic.py
```
