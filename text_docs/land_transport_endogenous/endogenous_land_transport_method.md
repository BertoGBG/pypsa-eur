# Endogenous land transport: method, code changes and tests

Review document for the branch `endogenous_land_transport` (option `sector: land_transport_endogenous`, default
`enable: false`). Draft, 12 December 2026, updated 13 December 2026 (soft maximum age, chargers as infrastructure). The branch is based on `energy_independency` (upstream master of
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
- **Fleet turnover with a soft maximum age of 20 years.** The existing fleet enters as vintages by age (ACEA,
  *Vehicles on European roads*, 2024, as in PyPSA-Eur PR #960), grouped by the horizon in which they reach 20 years;
  the cars already 20 or older in 2025 (25 % of the fleet) are replaced in the base year. A vehicle reaching 20
  years retires for free, as fast as the vehicle market allows: at most **6 % of the fleet per year** is renewed
  (the highest observed share of new vehicles in the road fleet is 5.0 %, 2019). Vehicles the market cannot replace yet drive on into the next
  horizon (at most 5 years). Younger vehicles may retire early at their **residual value** (purchase value
  depreciated linearly to zero at 20 years), a cost to society like a scrappage incentive (Section 3.6).
- **Chargers are infrastructure.** They have their own lifetime (30 years, technology-data) and are sized for the
  BEVs of all cohorts together, so replacing old BEVs by new ones reuses them. **Smart charging and V2G are kept**,
  sized with the BEV share exactly as `add_EVs` sizes them with the exogenous electric share, and retire with their
  BEV cohort.
- **Bounds on the zero-emission share** per year (`max_zero_emission_share`, `min_zero_emission_share`) act on
  the total ICE capacity of each node, vintages included.

### 1.1 What comes from where (in short)

| Element | Source | Where in the model |
|---|---|---|
| FCEV vehicle premium | technology-data: FCEV car − ICE car (annuity + FOM) | capital cost of the FCEV powertrain link |
| BEV vehicle premium | **none**: BEV − ICE car set to 0 by decision | — |
| Charging infrastructure **cost**, 74 €/MWh charged | heuristic (Section 4.2): NOW/RLI charger siting and power mix, Agora per-point costs, ICCT and Plötz for trucks; lifetime 30 years (technology-data); only the home wallbox cost is from technology-data | capital cost of the BEV charger link, scaled so the total is 74 € per MWh of BEV electricity whatever the charger size |
| Charger **power** | `add_EVs` sizing (number of cars × 11 kW at full share); 3.25–3.33 kW per MWh/yr in the runs, within about 10 % of the heuristic's 3.0 | constraint: chargers of all build years ≥ number of cars × 11 kW × BEV share of all cohorts |
| H2 refuelling stations | Clean Hydrogen Partnership KPIs (capex, maintenance); lifetime 30 years as technology-data; compression electricity assumed | own link between the H2 bus and the FCEV link |
| Fleet turnover | existing fleet by age (ACEA, as PR #960); maximum age 20 years; market cap 6 %/yr from Eurostat stocks and registrations of cars, vans and trucks; residual value from technology-data vehicle prices | cohorts at 20 years retire for free up to the cap (soft maximum age); younger ones at their residual value |
| Zero-emission bounds | config, per year | bounds on the total ICE share of each node |

Figure 3 (Section 3.4) shows every PyPSA component of a node and where each cost enters. In short: BEV pays its
chargers, FCEV the H2 stations and its vehicle premium, ICE nothing; retiring a vehicle before 20 years costs its
residual value, an extra term in the objective.

![Concept](figures/lte_concept.png)

*Figure 1. A: today, one fixed load per powertrain. B: with the option, per node; yellow and pink boxes carry the
infrastructure cost; ICE vintages are the existing fleet, retired at the soft maximum age of 20 years.*

## 2. Design decisions (agreed 12-13 December 2026)

| Topic | Decision | Why |
|---|---|---|
| Vehicle costs | none; ICE is the reference | avoid placeholder vehicle costs (the August 2026 design used them as marginal costs and was dropped) |
| BEV-ICE vehicle difference | 0 | −0.5 k€/car in 2030 to −4.2 k€ in 2050 (technology-data, Fraunhofer ISE): small, and equal in 2050 |
| FCEV premium | from technology-data, option `fcev_vehicle_premium` | +10.3 k€/car in 2030, 0 in 2050 |
| Hourly behaviour | shares fixed in every snapshot | with no vehicle cost an hourly choice would build an unlimited fleet and use the cheapest car each hour |
| Charging infrastructure | annual cost per MWh charged, on the BEV charger; 30-year lifetime; sized for the BEVs of all cohorts | chargers are infrastructure: a wallbox or a charging station serves several cars in a row; with the vehicle's lifetime every BEV generation would buy its chargers again |
| H2 stations | own link, shared by cars and trucks; 30 years | capex, maintenance and compression electricity (Section 4.3) |
| Smart charging, V2G | kept, sized with the BEV share, retire with their cohort | unchanged behaviour of `add_EVs`; no batteries of scrapped cars left in the model |
| Maximum age | 20 years for every vehicle (existing and new, all powertrains); soft: vehicles reaching it retire as far as the market cap allows, the rest at most 5 years later | a hard age limit drives sales in waves (Figure 4B); 20 years retire at the same horizon as 16-19 with 5-year steps, and a fleet of 20-year vehicles needs 5 %/yr of renewal, inside the market band |
| Existing fleet | ACEA ages (PR #960), groups aligned with the horizons; cars 20 or older in 2025 replaced in the base year at the observed zero-emission share | with groups labelled by their last year as in the PR, the 2005-09 group (43 %, all older cars included) would leave together in 2030 |
| Market cap | 6 %/yr of the fleet | one point above the highest observed share of new vehicles in the road fleet (5.0 %/yr in 2019: cars 5.4 %, vans 5.8 %, trucks 3.6 %, weighted by road energy): a transformation faster than ever observed, but still realistic; above the 5 %/yr a 20-year fleet needs |
| Renewal floor | none (`renewal_min: 0`) | the maximum age already gives the normal turnover; in the v11 runs a floor of 4.4 %/yr forced the scrapping of working 17-year-old BEVs in 2045-2050 (16-17 bn€/yr) |
| Early retirement | at the residual value, linear to zero at 20 years | a cost to society like a scrappage incentive; the oldest vehicles are the cheapest to retire |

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

### 3.4 PyPSA components and where the costs enter

![Components](figures/lte_components.png)

*Figure 3. Every component that `_add_land_transport_endogenous` adds at one node, with its buses and where its cost
enters: yellow = `capital_cost` (per MW and year, paid on the capacity built), pink = `marginal_cost` (per MWh
flowing), orange = an extra term in the objective written by solve_network, grey = no cost on the component. The
fuels (electricity, hydrogen, oil) are priced by the rest of the model. One powertrain link exists per build year
(cohort); the existing fleet adds ICE links for the build-year groups 2010, 2015, 2020 and 2024.*

| Component (type) | Buses | Cost | Value | Source |
|---|---|---|---|---|
| land transport (Bus) | — | — | no load; groups the powertrain links of a node | — |
| BEV charger (Link) | AC low voltage → EV battery, η 0.9, `p_max_pu` = plugged-in share | `capital_cost` | 74 €/MWh × E_BEV,i / P_full,i × nyears per MW; lifetime 30 y | heuristic (4.2); lifetime technology-data |
| EV battery (Store) | EV battery bus, `e_min_pu` = state of charge required at 7 am | none | e_nom = lt_ratio × p_nom of its BEV cohort | as `add_EVs` |
| V2G (Link) | EV battery → AC low voltage, η 0.9 | none | p_nom = lt_ratio × p_nom of its BEV cohort | as `add_EVs` |
| H2 refuelling (Link) | H2 → H2 refuelling (bus1); AC −0.09 MWh_el per MWh_H2 (bus2) | `capital_cost`, `marginal_cost` | capex 2,000 € per kg/day, annuity over 30 y at 7 % (116 k€/MW/yr); maintenance 0.3 €/kg (9 €/MWh) | Clean Hydrogen Partnership KPIs; lifetime technology-data |
| land transport oil (Link) | oil → land transport oil (bus1); CO2 → co2 atmosphere (bus2) | none | fuel price on the oil bus | upstream PyPSA-Eur |
| land transport EV-*year* (Link) | EV battery → land transport, efficiency 0, fixed profile | none; early retirement in the objective | residual value of a BEV | technology-data price |
| land transport fuel cell-*year* (Link) | H2 refuelling → land transport, efficiency 0, fixed profile | `capital_cost`; early retirement in the objective | FCEV − ICE annuity and FOM × cars per MW | technology-data |
| land transport ICE-*year* (Link) | land transport oil → land transport, efficiency 0, fixed profile | none; early retirement in the objective | residual value of an ICE car | technology-data price |

Cost formulas:

- **BEV chargers.** The heuristic gives an annual cost per MWh charged, `c = 74 €/MWh`
  (`charging_infrastructure_cost`, Section 4.2). The chargers of node *i* at full BEV share have the `add_EVs` size
  `P_full,i = number_cars_i × bev_charge_rate`, so their capital cost per MW is `c · E_BEV,i / P_full,i · nyears`,
  with `E_BEV,i` the BEV electricity per year at full share: at any BEV share the chargers cost `c` per MWh of BEV
  electricity. The heuristic's installed power (3.0 kW per MWh/yr) is not imposed; the `add_EVs` sizing gives
  3.25–3.33 kW per MWh/yr in the test runs, consistent with it.
- **FCEV:** the vehicle premium `max(capital_cost(FCEV car) − capital_cost(ICE car), 0)` per car and year
  (technology-data rows *Hydrogen fuel cell (passenger cars)* and *Liquid fuels ICE (passenger cars)*, annuity
  plus FOM), times the number of cars, per MW of FCEV link at full share; and the **refuelling station** link from
  the H2 bus to a node's *H2 refuelling* bus: capital cost from `h2_station_capex` (€ per kg/day), annuity at
  `discount_rate` over `h2_station_lifetime`, marginal cost `h2_station_maintenance` (€/kg), and
  `h2_station_electricity` MWh_el per MWh_H2 drawn from the node (bus2).
- **Early retirement** (Section 3.6): a non-negative variable *retired* per existing cohort, `retired = p_nom_max −
  p_nom`, enters the objective with the cohort's residual value per MW and year, `lt_retire_now`; zero for cohorts
  of 20 years or more.
- **Smart charging and V2G** carry no cost, as in `add_EVs`.

### 3.5 Chargers, EV batteries and V2G with the BEV share

`add_EVs` sizes the charger, the EV battery store (`bev_dsm`) and V2G with the electric share. Here:

```
Σ_build years p_nom(charger) ≥ P_full · Σ_BEV cohorts p_nom(BEV) / lt_peak(BEV)     P_full = number_cars · bev_charge_rate
e_nom(EV battery store, year y) = lt_ratio · p_nom(BEV, year y),   lt_ratio = number_cars · bev_energy · bev_dsm_availability / lt_peak(BEV)
p_nom(V2G, year y)              = lt_ratio · p_nom(BEV, year y),   lt_ratio = number_cars · bev_charge_rate · bev_dsm_availability / lt_peak(BEV)
```

At a BEV share `s` this gives exactly the capacities of `add_EVs` at electric share `s`.

- **Chargers are infrastructure.** One constraint per node covers the BEVs of all cohorts with the chargers of all
  build years (column `lt_charger_full` = `P_full`, constraint `add_land_transport_ratio_constraints`). When BEVs of
  an old cohort are replaced by new BEVs, the BEV share does not change and no charger is bought; new chargers are
  built only when the BEV share grows or chargers reach their 30-year lifetime (technology-data, all charging rows),
  i.e. not before 2055 for chargers built from 2025. The constraint is an inequality: if the BEV share fell, the
  chargers would stay as sunk capacity. Chargers have a cost, so the model builds no more than the constraint asks
  unless extra charging power has a system value.
- **EV battery and V2G belong to the cars.** Each cohort's store and V2G link are tied to the BEV link of the same
  node and build year; when part of a BEV cohort retires, its store and V2G shrink in the same proportion
  (`set_land_transport_retirement` makes them retirable with the cohort), so no batteries of scrapped cars remain.
  They have the vehicles' link lifetime (25 years, Section 3.6).

### 3.6 Fleet turnover: soft maximum age, market cap and residual value

![Fleet turnover](figures/lte_turnover.png)

*Figure 4. A: the fleet of 2025 by build year, from the ACEA age shares processed as in PR #960, in groups aligned
with the horizons; all cars older than 10 years are spread over 2005-2012 and everything older is in 2005, so the
oldest group holds 25 % of the fleet. These cars are 20 or older and are replaced in the base year. B: with a hard
maximum age, all vehicles reaching it must leave in that horizon, and new vehicles equal those leaving: 15 years
(PR #960) gives waves of 45-57 % of the fleet; 20 years leaves one wave of 36 % in 2045, when the 2025 replacement
cohort reaches 20 together with the youngest of today's cars. C: this branch: the vehicles reaching 20 retire for
free up to the cap (30 % per horizon); in 2045 6 % of the fleet drives on and retires first in 2050. Yellow: room
for early retirement of younger vehicles, at their residual value.*

**Why a soft maximum age.** With no vehicle costs and no wear, the model buys new vehicles only when old ones are
forced out, so an age limit turns the age structure into sales. A hard limit produces waves (Figure 4B) that the
vehicle market could never deliver. The soft limit keeps the age limit but never asks the market for more than it
can deliver: vehicles at 20 years leave first, as fast as the cap allows, as in reality old cars stay on the road
longer when new ones are scarce (2021-2022).

**Fleet data, passenger cars** (Eurostat `road_eqs_carage` stock and `road_eqr_carpda` new cars, the 31 model
countries that report every year; UK, Montenegro and Serbia have gaps):

| Year | Fleet (M cars) | New cars (M) | New ÷ fleet | Cars leaving (M) = new − growth | Leaving ÷ fleet |
|---|---|---|---|---|---|
| 2014 | 232.3 | 10.6 | 4.6 % | 7.8 | 3.3 % |
| 2017 | 244.6 | 13.3 | 5.4 % | 7.4 | 3.0 % |
| 2019 | 253.6 | 13.8 | 5.4 % | 9.2 | 3.6 % |
| 2020 | 256.6 | 10.6 | 4.1 % | 7.6 | 3.0 % |
| 2022 | 262.1 | 9.9 | 3.8 % | 7.3 | 2.8 % |
| 2024 | 269.9 | 11.3 | 4.2 % | 7.1 | 2.6 % |

The fleet grew by 18 % from 2013 to 2024 (1.5 %/yr); 2.6-3.6 % of the cars left each year (scrapped or exported),
and new cars were 3.8-5.4 % of the fleet. Vans and trucks (Eurostat `road_eqr_lormot`, `road_eqs_lormot`, the 26-27
countries reporting every year):

| New vehicles ÷ fleet | 2017 | 2019 | 2020 | 2022 | 2024 |
|---|---|---|---|---|---|
| cars (62.6 % of road energy) | 5.5 % | 5.4 % | 4.1 % | 3.8 % | 4.2 % |
| vans ≤ 3.5 t (11.8 %) | 5.6 % | 5.8 % | 4.7 % | 4.1 % | 5.2 % |
| trucks > 3.5 t, buses as trucks (25.6 %) | 3.3 % | 3.6 % | 2.8 % | 2.7 % | 3.8 % |
| **road fleet, energy-weighted** | 4.9 % | **5.0 %** | 3.9 % | 3.5 % | 4.2 % |

The model works with shares of a fixed driving demand, so what matters is the share of new vehicles: the cap of
6 %/yr is one point above the highest observed 5.0 %, i.e. a faster transformation than ever observed but within
reach of the vehicle market. A fleet of 20-year vehicles needs 5 %/yr, so ageing alone stays below the cap in the
long run. (The vehicles leaving the fleet, new minus fleet growth, are too
noisy for vans and trucks to use: national stock definitions change, e.g. trucks −12 % in 2024.) The rates are shares of the fleet and
apply to the whole land-transport demand without counting vehicles: a new car is assumed to drive as much as the
average car (in reality new cars drive more, so the real fleet renews its kilometres somewhat faster).

**Rules.**

- **Existing fleet.** In the base year `add_existing_land_transport` splits the base-year ICE capacity (the ICE
  maximum allowed by the zero-emission bounds) by build year with the shares of `car_ages_file` (ACEA 2024, the
  same report and processing as PR #960, Section 4.4), grouped in five-year groups aligned with the horizons and
  labelled by their last year (2006-10 → 2010, 2011-15 → 2015, 2016-20 → 2020, 2021-24 → 2024), so all vehicles of
  a group reach 20 in the same horizon. The group at or beyond the maximum age (2005 and older, 25 %) is left out:
  the base year's new links replace it, at the base year's zero-emission share (5 %, pinned), i.e. mostly with
  combustion cars, as the cars bought in recent years were. Each group is a fixed link with the driving profile.
- **Carry-over.** `add_brownfield` copies the previous horizon's links (static data, the `lt_*` columns and the
  time series) as fixed capacities. The link lifetime is the maximum age plus `max_age_extension` (20 + 5 years),
  only a backstop: brownfield removes a cohort at `build_year + 25 ≤ year`.
- **Retirement** (`set_land_transport_retirement`, after the carry-over). Every existing cohort becomes retirable:
  its capacity is a variable between 0 and its existing capacity (no capital cost: sunk). Its residual value per MW
  and year, `lt_retire_now`, enters the objective through the retired capacity (Section 3.4). Cohorts with
  `build_year + 20 ≤ year` are **overdue**: their value is zero.
- **Soft maximum age and cap** (`add_land_transport_renewal`), per node, as shares of the fleet:

  ```
  new vehicles of the horizon   Σ_new p_nom / lt_peak  ≤  max(renewal_max × years, gap)
  overdue cohorts retire        Σ_overdue (p_nom_max − p_nom) / lt_peak  ≥  min(overdue share, max(cap − gap, 0))
  ```

  with `gap` the share removed by the backstop lifetime. Overdue vehicles retire as far as the cap allows; the rest
  drives on and is the first to retire in the next horizon. Since the shares add up to one, every retired vehicle is
  replaced by a new one of the model's choice.
- **Early retirement at the residual value.** Vehicles younger than 20 years may retire as well, within the cap,
  paying their residual value: purchase value of the powertrain (technology-data investment, e.g. 31,432 € for an
  ICE passenger car in 2030) depreciated linearly to zero at `residual_value_life` = 20 years (a cohort's age is
  that of its mean build year, half a horizon before its label), times the number of cars per MW of the link,
  spread over the years of the horizon. A cohort labelled 5 years before the horizon (mean age 7.5 years) costs 63 %
  of its price, one labelled 15 years before 13 %. This is
  the cost of a scrappage incentive that compensates owners for the value of their cars, a cost to society. A fixed
  value per retired vehicle (a flat incentive) can be set instead via `early_retirement_cost`. The purchase cost of
  the new vehicles is not counted (no vehicle costs).
- **Zero-emission bounds.** `1 − zev_max ≤ Σ s_ICE,i ≤ 1 − zev_min` on the total ICE capacity of a node (new link
  plus kept cohorts), a constraint in solve_network (`add_land_transport_ice_constraints`).

The consequence: the fleet renews at 20-30 % per horizon (Figure 4C); the zero-emission share grows by at most the
new vehicles of each horizon, and faster than ageing only if the savings exceed the residual value of the younger
vehicles retired.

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
Table 1 (2030 build-out); O&M NPM (2020); home wallbox from technology-data (1,264 €, 2030). Lifetime 30 years, as
all charging rows of technology-data (Lanz et al. 2022, *Nat. Commun.* 13:5277, use 15), and 7 % (Lanz et al.).

| Location | Energy share | kW per point | Annual cost, € per MWh charged |
|---|---|---|---|
| Home | 45.0 % | 11 | 73 |
| Workplace | 12.7 % | 22 | 141 |
| Customer car park | 3.7 % | 26 | 107 |
| Kerbside | 15.8 % | 23 | 90 |
| Urban fast hub | 7.5 % | 210 | 76 |
| Motorway fast hub | 15.3 % | 265 | 95 |
| **Cars** | | | **89** (3.9 kW per MWh/yr) |

Checks against the study: 506,000 public points (study 520,000), 67,500 HPC points (68,000), 27.1 GW public power
(23.3-32.4 GW), 2.0 kW public per BEV (1.8).

**Trucks.** ICCT (2025), *Charging infrastructure needs for battery electric trucks in the EU by 2030*: overnight
charging 68 % of the power, public CCS 14 %, MCS 15 % (pp. 3, 22-23); utilisation 24 % overnight, 15 % public
(pp. 20-21). MCS cost from Plötz et al. (2025, Fraunhofer ISI, EVS38, Table 1): about 580 €/kW incl. grid
connection.

| Truck charging | Energy share | € per kW | € per MWh charged |
|---|---|---|---|
| Overnight (depot and public) | 79 % | 635 | 29 |
| CCS 350 kW | 10 % | 543 | 35 |
| MCS 750 kW | 11 % | 580 | 49 |
| **Trucks** | | | **32** (0.54 kW per MWh/yr) |

**Whole land-transport demand** (cars, two-wheelers and vans as cars; buses as depot charging; road-energy
weights of Section 3.1): **3.0 kW installed per MWh/yr and 74 € per MWh charged** (1.4 € per 100 km); with the
15-year lifetime of Lanz et al. it would be 97 €/MWh.

**Formula** (`charging_heuristic.py`). For each car charging location *l* with energy share `e_l` of the energy
charged `E`:

```
points_home  = 0.6 × (BEV + PHEV fleet)                     [one wallbox per car with a home charger]
points_l     = e_l · E / (kWh per point and day_l × 365)     [other locations, NOW/RLI Table 07]
cost_l       = points_l · (capex_l · CRF + O&M_l) / (e_l · E) [€ per MWh charged at l]
c_cars       = Σ_l e_l · cost_l                               (= 89 €/MWh)
CRF          = r / (1 − (1 + r)^−n) = 0.081   (r = 7 %, n = 30 years)
```

with `capex_l` the Agora cost per point of the location's power mix (interpolated between the 11, 50, 150 and
350 kW classes) and `O&M_l` 250 €/point/yr up to 22 kW, 600 €/point/yr above. Trucks per kW of charger:
`cost = €/kW · kW per MWh/yr · CRF + O&M`, with `kW per MWh/yr = 1 / (8.76 · utilisation)` (= 32 €/MWh). The whole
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
paid endogenously, and smart charging and V2G reduce it. The 74 €/MWh covers the chargers and their grid
connection (Agora costs include it); a multiplier for distribution expansion would count it twice. For a
sensitivity on charging costs, change `charging_infrastructure_cost`. The H2 stations draw their electricity at the
high-voltage node.

### 4.3 Hydrogen refuelling stations

Clean Hydrogen Partnership, SRIA KPIs (2022), *KPIs for hydrogen refuelling stations*: 2030 capex 1-3 k€ per kg/day
(700 bar, 200-1,000 kg/d stations), maintenance 0.3 €/kg. Defaults: `h2_station_capex` 2,000 € per kg/day
(central value), `h2_station_maintenance` 0.3 €/kg, 30 years, 7 %. That is 1.44 M€ per MW of H2 throughput,
116 k€/MW/yr, i.e. 17 €/MWh at 80 % utilisation plus 9 €/MWh maintenance. The lifetime is not in the KPIs;
30 years as technology-data's hydrogen refuelling rows. `h2_station_electricity` = 0.09 MWh_el/MWh_H2, i.e. about 3 kWh per kg for compression
and pre-cooling, is an **assumption** to be sourced.

### 4.4 Existing fleet by age

ACEA (February 2024), *Vehicles on European roads*, tables *Cars by age* (p. 11) and *Trucks by age* (p. 13), the
report PR #960 downloads. `build_existing_vehicle_ages.py` reads the tables with PyMuPDF (PR #960 uses tabula,
which needs Java) and applies the PR's processing: five-year totals spread over their years (`distirbute_cars`),
shares of the total, missing countries filled with the mean, the ">10 years" class spread over earlier years
(`distribute_older_ages`). Output `car_ages.csv` (29 countries) and `truck_ages.csv` (28), in the PR's format.
Checked: Austria and Czechia equal the report, shares sum to one per country. The model uses `car_ages.csv` for the
whole land-transport fleet (cars carry most of the demand); countries not in the report get the mean. In the model
the build years are grouped by the horizon in which they reach 20 years (Section 3.6), not as in the PR.

## 5. Code changes

![Code map](figures/lte_code_map.png)

*Figure 5. Where the changes sit in the workflow and what each step writes or enforces.*

| File | Function (line) | Change |
|---|---|---|
| `scripts/prepare_sector_network.py` | `add_land_transport` (3865) | with `enable: true` calls `_add_land_transport_endogenous` and returns; the exogenous path is untouched |
| | `_land_transport_fixed_profile` (3998) | full-fleet fuel profile `F/max F` and its peak |
| | `_set_lt_ratio` (4014) | writes the `lt_ratio` column (EV battery store, V2G) |
| | `_add_land_transport_endogenous` (4030) | buses, powertrain links, charger (30 y), EV battery store, V2G, H2 station, oil supply; columns of Section 5.2 |
| `scripts/_helpers.py` | `set_land_transport_retirement` (1110) | after the carry-over: existing cohorts retirable (overdue free, younger at the residual value), EV batteries and V2G retirable with their BEV cohort, market cap of the horizon |
| `scripts/add_existing_baseyear.py` | `add_existing_land_transport` (1136), call at the end of `main` (1304) | ICE vintages by age in groups aligned with the horizons; cars at or beyond the maximum age left out (replaced in the base year); added after the heating capacities |
| `scripts/add_brownfield.py` | threshold exemption (151), call of `set_land_transport_retirement` (565) | land-transport assets (cohorts, chargers, stores, V2G) carried over at any size |
| `scripts/solve_network.py` | `add_land_transport_share_constraints` (1060), `add_land_transport_ice_constraints` (1092), `add_land_transport_renewal` (1123), `add_land_transport_retirement_cost` (1187), `add_land_transport_ratio_constraints` (1213), calls in `extra_functionality` | shares add up to one; zero-emission bounds on total ICE; market cap and soft maximum age (overdue cohorts retire up to the cap); residual value of retired cohorts in the objective; chargers cover the BEVs of all cohorts; EV battery and V2G tied to their BEV cohort |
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
| `vehicle_lifetime` | 20 | maximum age, years, of every vehicle (existing and new); soft: overdue vehicles retire for free up to the cap |
| `max_age_extension` | 5 | years a vehicle may drive beyond the maximum age while the market cannot replace it; link lifetime = 25 (backstop) |
| `renewal_min` | 0 | optional floor on fleet renewal per year (off: ageing gives the normal turnover) |
| `renewal_max` | 0.06 | cap on fleet renewal per year (vehicle market, road fleet) |
| `early_retirement` | `true` | vehicles younger than the maximum age may retire early at `early_retirement_cost` |
| `early_retirement_cost` | `residual_value` | purchase value depreciated linearly to zero at `residual_value_life`; or a fixed value per vehicle |
| `residual_value_life` | 20 | years to zero residual value (= maximum age) |
| `car_ages_file` | `""` | age shares of the existing fleet (PR #960 format); empty = uniform over the maximum age |
| `charging_infrastructure_cost` | 74.0 | € per MWh of BEV electricity per year (30-year chargers) |
| `charger_lifetime` | 30 | charger lifetime if technology-data has no charging row (it has: 30) |
| `fcev_vehicle_premium` | `true` | FCEV − ICE vehicle cost from technology-data |
| `h2_station_capex`, `_lifetime`, `_maintenance`, `_electricity` | 2000, 30, 0.3, 0.09 | € per kg/day, years, € per kg, MWh_el per MWh_H2 |
| `discount_rate` | 0.07 | for the H2 station and vehicle annuities |

### 5.2 New columns

| Column | On | Meaning | Used by |
|---|---|---|---|
| `lt_peak` | powertrain links (new and vintages) | capacity at a share of one, `max F` | share, renewal, charger constraints |
| `lt_lifetime`, `lt_max_age` | powertrain links | link lifetime (backstop, 25) and maximum age (20) | `set_land_transport_retirement` |
| `lt_overdue` | existing cohorts | 1 if `build_year + lt_max_age ≤ year` | `add_land_transport_renewal` |
| `lt_ratio` | V2G links, EV battery stores | capacity per MW of their BEV cohort | ratio constraint |
| `lt_charger_full` | BEV charger links | charger capacity at full BEV share (cars × 11 kW) | charger constraint |
| `lt_ice_min`, `lt_ice_max` | new ICE link | bounds on the total ICE capacity of the node | `add_land_transport_ice_constraints` |
| `lt_renew_min`, `lt_renew_max` | powertrain links | renewal floor (off) and cap, share of the fleet per year | `set_land_transport_retirement` |
| `lt_renew_min_share`, `lt_renew_max_share` | new powertrain links | floor and cap of the horizon (rate × years) | `add_land_transport_renewal` |
| `lt_price`, `lt_value_life` / `lt_retire_value` | powertrain links | purchase value per MW and years to zero value / fixed value per MW | `set_land_transport_retirement` |
| `lt_retire_now` | retirable cohorts | residual value per MW and year in this horizon (0 if overdue) | `add_land_transport_retirement_cost` |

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

Soft maximum age (`solve_network.py`, `add_land_transport_renewal`, per node):

```python
cap = max(renew_max_share, gap)                       # gap: share removed by the backstop lifetime
n.model.add_constraints(new_share <= cap, name=f"Link-lt_renew_max-{bus}")
share_due = (overdue.p_nom_max / overdue.lt_peak).sum()
rhs = min(share_due, max(cap - gap, 0.0))             # overdue vehicles retire as far as the cap allows
kept = sum(p_nom.loc[i] / overdue.at[i, "lt_peak"] for i in overdue.index)
n.model.add_constraints(share_due - kept >= rhs, name=f"Link-lt_overdue-{bus}")
```

Chargers for the whole BEV fleet (`add_land_transport_ratio_constraints`, per EV battery bus):

```python
lhs = p_nom.loc[new_chargers].sum() - sum(full / bev.at[i, "lt_peak"] * p_nom.loc[i] for i in bev_extendable)
rhs = full * (bev_fixed.p_nom / bev_fixed.lt_peak).sum() - old_chargers.p_nom.sum()
n.model.add_constraints(lhs >= rhs, name=f"Link-lt_chargers-{ev_bus}")
```

## 6. Tests

GenomeDK, 50 nodes, 336-h averaging (27 snapshots), myopic 2025-2050, based on the v10 slow reference case
`ui_slow` of the energy-independence paper (`config/test_ei/scenarios_lte.yaml`):

- **`lte_regression`**: the zero-emission share pinned to the slow path (min = max = 0.05, 0.2, 0.45, 0.7, 0.85,
  1), no fuel cells, charging infrastructure cost 0. Should reproduce `ui_slow` as far as fleet turnover allows.
- **`lte_endogenous`**: free choice from 2030 (defaults), unlimited imports.
- **`lte_early`**: the v10 `early_fast` case (independence 2036) with endogenous land transport instead of the
  fast transport path.

Launch: `cluster/run_snakemake_lte_local.sh` (one SLURM allocation, local execution). Checks:
`cluster/lte_check.py` (system totals), `cluster/lte_nodes.py` (shares, existing ICE and bounds per node),
`cluster/lte_results.py` and `cluster/lte_retire.py` (shares, new vehicles and retirements per horizon).

**Current design (soft maximum age 20 y, cap 6 %/yr, chargers 30 y): job 12729250, running since 13 December
2026; results to be added here.**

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

### 6.1 Earlier designs and what they showed

**Renewal band (v11 runs, 90 nodes, 2026-12-12; floor 4.4 %/yr, cap 5.3 %/yr, maximum age 25 y, residual value to
zero at 23 y).** All 30 solves optimal, shares add up to one, no load shedding. Zero-emission share with unlimited
imports 28/57/83/98/100 % (2030-2050), with independence by 2036 31/60/86/100 %. Two artefacts led to the current
design: in 2035 single nodes renewed up to 46 % when the backstop retired the 2005-09 group at 25 years, and in
2045-2050 the floor forced the scrapping of about 17-year-old BEVs (still 24 % of their value with linear
depreciation over 23 years) at 16-17 bn€/yr in every scenario. Hence no floor, a soft maximum age of 20 years and
depreciation to zero at 20 years.

**Hard maximum age (job 12695516).**

Settings: hard maximum age 20 years, market cap 17 million new vehicles per year (27.8 % of the fleet per horizon),
early retirement at the remaining value. Three scenarios on the v10 basis (50 nodes, 336 h): `lte_endogenous`
(unlimited imports, free choice), `lte_early` (independence 2036, the v10 `early_fast` case with endogenous land
transport instead of the fast transport path) and `lte_regression` (zero-emission share pinned to the slow path).
`lte_endogenous` and `lte_early` solve all six horizons; `lte_regression` is infeasible in 2050 (below).

![Results](figures/lte_results.png)

*Figure 6. Powertrain shares weighted by distance driven, with the zero-emission share of the paper's fast and slow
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
model in 2025 (526.93 vs 526.90 bn€) and showed the turnover waves of Figure 4B.

## 7. Points for review

1. **Soft maximum age instead of a hard limit or a renewal band.** One maximum age (20 years) for all powertrains
   and for the existing fleet; the evidence on BEV lifetimes is mixed, so equal ages are the neutral choice
   (technology-data also gives all passenger cars the same lifetime). With 5-year horizons, 16-20 years retire at the
   same horizon.
2. **Market cap for the whole road fleet.** 6 %/yr, one point above the record of cars, vans and trucks weighted by
   road energy (5.0 %, 2019); buses are
   not in Eurostat and are assumed to renew like trucks. The same European rate applies to every node (national
   rates differ).
3. **Base-year replacement.** The 25 % of cars 20 or older in 2025 are replaced in the base year, mostly by
   combustion cars (pinned zero-emission share); in reality they were replaced gradually. This cohort reaches 20 in
   2045 together with the youngest of today's cars: 36 % of the fleet is overdue, the cap takes 30 %, 6 % drives
   on to 2050.
4. **Residual value.** Linear depreciation to zero at 20 years, from technology-data passenger-car prices for all
   vehicles (trucks priced as cars). Real used-car values fall faster in the first years; linear is a deliberate
   simplification (agreed 13 December 2026). A fixed value per vehicle (a flat scrappage incentive) is available.
5. **Single representative buyer.** With equal vehicle costs and a linear model, the cheapest powertrain takes all
   new sales (in practice BEVs); a market split would need heterogeneous costs, e.g. charging costs rising with the
   BEV share (home charging first, public and fast charging later).
6. **Charging peaks.** The chargers are sized as in `add_EVs` (11 kW per car at full share) and may charge 80-95 % of
   the cars at once (`bev_avail_mean`, `bev_avail_max`): about 29 times the average BEV demand. The brakes are the
   EV battery store (50 % of the batteries, 80 % charged at 7 am) and the cost of the distribution grid. Standard
   PyPSA-Eur behaviour, invisible at 336 h; to be checked in the first 3-hourly production run.
7. **Chargers as an inequality.** Chargers of all build years must cover the BEV fleet; they may exceed it (sunk
   chargers if the BEV share fell, or extra charging power if it has a system value). Check in the results that
   charger capacity stays close to cars × 11 kW × BEV share.
8. **Car ages for the whole fleet.** Trucks are 20 % of road energy and have a different age structure
   (`truck_ages.csv` exists). Splitting trucks would need a separate demand, which PyPSA-Eur does not have.
9. **ACEA data end in 2022**; 2023-2024 registrations are missing from the age shares (they fall to the base-year
   link).
10. **Horizons of five years.** The existing-fleet groups are aligned with five-year steps from the base year;
    other horizon steps work but the groups then do not match the horizons exactly.
11. **`h2_station_electricity`** (0.09 MWh_el/MWh_H2) is an assumption to be sourced.
12. **Efficiency-0 links.** Statistics and energy balances show fuel consumption of the powertrain links with no
    output; plots of the land-transport bus are empty by design.
13. **Constraints per node** are built in Python loops (50-90 nodes: negligible; check at high resolution).
14. **The number of cars** sizes chargers, EV batteries and V2G as in `add_EVs`, although the demand includes trucks
    and buses (existing PyPSA-Eur simplification).
15. **Cost data cache.** The cached technology-data costs used by the runs (`.snakemake/storage`) are older than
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
