#The attached pdf contains the mathematical optimizations for the model.
Each time you run the run_optimization.py you get the KPI summary.

#To get the visual feel run the command in the terminal ->python genrate_charts.py ->dont forget to view result_dashboard.png

#The architecture diagram.png contains the systme workflow for the model



# Renewable Fleet Optimization Framework

This repository contains a MILP-based decision framework that dispatches a 12 GW renewable portfolio (60 % wind, 40 % solar) across five Indian regions. The model jointly optimises energy allocation, storage cycling, and inter-regional wheeling while enforcing robust P90 weather bounds, reserve margins, and hard reliability targets.

## Key Capabilities
- Optimisation-first Core: PuLP/CBC MILP with hourly resolution, storage dynamics, transmission limits, and revenue-cost balancing.
- Robust Weather Handling: Uses mean and P90 (μ − 1.28σ) generation estimates with adaptive reserves to absorb volatility.
- Reliability Guardrails: Enforces ≥97 % served energy overall plus a 90 % per-hour floor and evening state-of-charge readiness.
- Granular KPI Reporting: Computes loss fractions, EBITDA, hourly reliability, storage and transmission losses, and curtailment metrics.
- Deterministic Data Generator: Creates 24-hour synthetic demand, price, and generation profiles aligned to regional capacities.
- Ready for Case Study Artifacts: Scripts to dump deterministic features, hourly logs, and plots for presentation decks.

## Repository Layout
```
data/                 Synthetic inputs, configuration, CSV export helpers


optimization/         Legacy location of the optimiser (kept while refactoring; mirrors model/)

visualization/        Notebook and scripts for plotting KPI dashboards

run_optimization.py   Main entry point that generates data, solves the MILP, prints KPIs

baseline_comparison.py, bottleneck_analysis.py, test_data.py  Diagnostics and sanity checks

requirements.txt      Minimal Python dependencies
results_dashboard.png Sample visuals
```

## Quick Start
1. **Create & activate a virtual environment (recommended).**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies.**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run the optimisation workflow.**
   ```powershell
   python run_optimization.py
   ```
   The script builds deterministic inputs, solves the MILP with CBC, and prints KPI summaries to the console.

## Generated Outputs
- Console KPI block with overall reliability, minimum hourly reliability, loss fraction, revenue, costs, EBITDA, and margin.
- In-memory result dictionaries (`CoreOptimizer.extract_results`) exposing dispatch, flows, SoC, and slack variables for downstream analytics.
- Optional CSV exports via helper scripts (e.g., `scripts/save_features.py`) for deterministic features or hourly logs.

## Configuration Highlights (`data/config.py`)
- `CAPACITY_PER_REGION`: Wind/solar split for each of the five zones (totalling 12 GW).
- `STORAGE_CONFIG`: Energy and power ratings plus round-trip efficiencies for batteries and pumped hydro.
- `TRANSMISSION_CAPACITY` & `TRANSMISSION_LOSS`: Directed corridor limits with rule-based wheeling losses.
- `P90_K`, `SOLAR_CV`, `WIND_CV`: Weather volatility knobs; P90 derived as μ − kσ.
- `COST_*`: Storage cycling, wheeling, curtailment, and value of lost load penalty levels.
- `RELIABILITY_TARGET`: Overall minimum service level (default 0.97).
- `SOLVER_TIME_LIMIT`: CBC time cap in seconds for the single-day horizon.

Adjusting these values lets you stress-test different reserve strategies, market price regimes, or infrastructure topologies without touching model logic.

## Model Anatomy (`model/core_optimizer.py`)
- **Decision Variables:** Hourly dispatch, charge/discharge, storage SoC, inter-regional transfers, served/unserved demand, curtailment, and charge/discharge binary mutex.
- **Objective:** Maximise market revenue minus storage degradation, wheeling, curtailment, and unserved-energy penalties.
- **Constraints:**
  - Regional power balance with imports/exports and storage interaction.
  - Generation limits using mean availability (P90 reserved capacity) and adaptive reserves.
  - Storage dynamics with efficiency losses and terminal SoC readiness.
  - Transmission limits with directional losses.
  - Global ≥97 % reliability plus 90 % per-hour floor and evening SoC ≥75 % of capacity.

## Interpreting KPIs
- **Reliability (overall):** Fraction of total demand served during the day; the model enforces ≥97 %.
- **Min hourly reliability:** Tightest hour’s served share; highlights stress periods despite the global target.
- **Loss fraction:** Combined storage and wheeling losses as a share of total generation; benchmarked against baseline 11 %.
- **EBITDA & Margin:** Revenue from dispatched energy minus modeled costs; helps quantify trade-offs when pushing reliability.

## Extending & Integrating
- Swap `pulp.PULP_CBC_CMD` with commercial solvers (e.g., Gurobi) by editing `model/solver_config.py` for faster or larger horizons.
- Replace the deterministic generator with actual forecasts by populating the `data` dictionary (`generation`, `demand`, `price`) before instantiating `CoreOptimizer`.
- Export results to `pandas` or visualization notebooks under `visualization/` to build dashboards or sensitivity studies.

## Troubleshooting
- **Infeasible model:** Check reserve levels, ensure transmission graph provides sufficient connectivity, and confirm demand does not exceed generation + storage headroom.
- **Slow solve times:** Tighten the horizon, relax binary mutex (allow simultaneous charge/discharge with penalties), or use a stronger solver.
- **Unexpected KPIs:** Re-run `test_data.py` to inspect hourly supply-demand balance, or compare against `baseline_comparison.py` for regression detection.

For further refinements—such as restructuring modules under `model/` only, shipping PDFs, or producing visual dashboards—refer to the scripts in `visualization/` and the diagnostic helpers in the repository.
