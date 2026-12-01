# Cluster configs and launch scripts (GenomeDK)

Copies of the files that live untracked on the cluster (`config/test_ei/`, repository root),
kept here so the main runs and the dispatch analysis can be reproduced.

| File | Where it lives on the cluster | What it does |
|---|---|---|
| `scenarios_main.yaml` | `config/test_ei/` | Main cases of the paper (2026-12-01): a, b-fuel, b-total, all with the LULUCF correction, fast electrification of land transport and CO2 storage at 250 Mt/yr from 2045 |
| `main.yaml` | `config/test_ei/` | Run config: scenario mode, 50 nodes (via `config.ei_base.yaml`), 336 h averaging, weather 2013 |
| `run_snakemake_main.sh` | repo root | Snakemake orchestrator for the main cases (`--configfile config.ei_base.yaml config.weekend_batch_50_1095seg.yaml test_ei/main.yaml`); submitted with sbatch, partition normal |
| `scenarios_imp.yaml` | `config/test_ei/` | Earlier total-cap runs (imp_*); gas/oil/coal per-carrier limits set non-binding (99999) since 2026-12-01 |
| `run_dispatch_main_2035.sh`, `run_dispatch_main_2030_v2.sh` | repo root | Price-shock dispatch (Note S16) on the main cases, via `scripts/dispatch_price_shock.py` |
| `run_dispatch_validate3.sh` | repo root | Validation of the dispatch at model prices on tr_a1, tr_b1, imp_b1 2035 |

Dispatch method (`scripts/dispatch_price_shock.py`): fix all capacities of a solved network, set the
fossil fuel prices of the case, add load shedding and load sinks at 1e5 EUR/MWh at every bus (PyPSA-Eur's
`add_load_balance_components`) to absorb numerical residues of the fixed barrier solution, re-add the custom
constraints (CO2 atmosphere, like-for-like, total import cap), and solve with the grid-loss and unit-commitment
options of the capacity runs. Validated 2026-12-01: at model prices the operating cost matches the capacity
run within 0.1-0.3 % and the slack is below a few hundred units per year.
