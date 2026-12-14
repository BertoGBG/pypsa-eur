# Running PyPSA-Eur on Sophia (DTU)

Notes from the runs of December 2026 (checkout `~/workspace/pypsa-eur_base`, upstream master 84b13ce9 with local
edits; also `~/workspace/pypsa-eur_AA/pypsa-eur`). A copy of this file is in `~/workspace/README_SOPHIA.md` on Sophia.

## Partitions

| Partition | Nodes | Time limit | Who | Use |
|---|---|---|---|---|
| `workq` | 239 standard, 32 cores | 2 days | all | preparation (`stage 1`), small jobs |
| `fatq` | 16 fat, sn109–124, 32 cores, 256 GB | **3 days** | all | solves |
| **`windfatq`** | 16 fat, sn125–140, 32 cores, 256 GB | **none** | group `vind` (DTU Wind, we are in it) | **long solves: use this** |
| `windq` | 239 standard | none | group `vind` | long small jobs |

- Slurm on Sophia does not track memory (`RealMemory=1`): always request whole nodes with `--exclusive`.
- `windfatq` has the same fat nodes as `fatq` but no time limit: submit long solves with `-p windfatq -t 7-00:00:00`
  (or longer). A running job's limit cannot be raised by users; queue a continuation instead (below).
- Check access with `scontrol show partition windfatq` (`AllowGroups=vind`) and `id -Gn`.

## Memory and time measured (90 regions with 336-h, or 50/90 regions with 4-h averaging, myopic 2025–2050)

Peak per horizon from `results/<run>/logs/solve_network/memory_<year>.log` (lines `MEM <MB> <time>`):

| Run | Peak memory | Solve time per horizon | Total |
|---|---|---|---|
| 50 regions, 4h (`base_50n_4h`) | 83–88 GB, flat over horizons | 1.5–3.5 h | ~20 h |
| 90 regions, 4h (`base_90n_4h`) | 150–156 GB | 9–17 h (2035 stalled numerically) | > 3 days |
| 90 regions, 3h (`base_90n_3h`) | expected ~205–215 GB | expected 12–25 h | ~4–5 days |

About 240 GB of the 256 GB is usable. 90 regions at 2h (~310 GB) does not fit.

## Setup (pixi, Gurobi)

- Sophia runs CentOS 7 (glibc 2.17) on login and compute nodes. The upstream pixi lock needs glibc ≥ 2.28: add
  `[system-requirements] libc = "2.17"` to `pixi.toml`, pin `gurobi = "==12.0.3"` (the token server serves ≤ 12) and
  `pixi install`. pixi is at `~/.pixi/bin/pixi`.
- Gurobi: token server `sophia1.hpc.ait.dtu.dk` (licence file `~/gurobi.lic`); Gurobi 11 and 12 work, 13 untested.
- `config/config.sophia.yaml` (add as the last config file) sets `solver_dir: /scratch`.
- `import pypsa` over NFS on the login node takes minutes: run Python on compute nodes or with timeouts.
- Upstream bug met with 50 regions: `add_existing_renewables` KeyError for a country without capacity of a technology
  (IRENA row missing), patched locally in `scripts/add_existing_baseyear.py`.
- The default country set needs at least 39 regions.

## Two-stage submission

Stage 1 (download, build, cluster, compose the 2025 network) on a standard node; stage 2 (all solves, summaries) on a
fat node, started when stage 1 succeeds. Each run has its own `resources/<run>/` directory, so runs in parallel do not
clash.

```bash
cd ~/workspace/pypsa-eur_base
j1=$(sbatch --parsable -p workq --exclusive -N1 -t 2-00:00:00 -J <name>-prep \
     -o logs_sophia/stage1-%j.log run_stage1_prepare_<run>.sh)
sbatch -p windfatq --exclusive -N1 -t 7-00:00:00 -J <name>-solve --dependency=afterok:$j1 \
     -o logs_sophia/stage2-%j.log run_stage2_solve_<run>.sh
```

The scripts call `pixi run snakemake ... --configfile config/config.<run>.yaml` with `--rerun-incomplete`.

**Continuing after a time limit.** Snakemake resumes from the last solved horizon, but a job killed by the limit leaves
its lock: unlock first (`run_stage2_resume_90n.sh` does both):

```bash
~/.pixi/bin/pixi run snakemake --unlock --configfile config/config.<run>.yaml
~/.pixi/bin/pixi run snakemake --cores 32 --resources mem_mb=245000 --rerun-incomplete --configfile config/config.<run>.yaml
```

A continuation can be queued while the first job runs: `sbatch ... --dependency=afterany:<jobid> run_stage2_resume_<run>.sh`.

## Monitoring

```bash
squeue -u $USER -o "%i %j %P %T %M %l %R"
tail -3 results/<run>/logs/solve_network/solver_<year>.log      # barrier progress
awk '$1=="MEM" && $2>m {m=$2} END {print m/1024 " GB"}' results/<run>/logs/solve_network/memory_<year>.log
```

Numerical stalls (barrier iterations far above ~180, "Consider ... NumericFocus"): restart that horizon with stronger
numerics (e.g. `BarHomogeneous: 1` or `NumericFocus`) in the solver options.
