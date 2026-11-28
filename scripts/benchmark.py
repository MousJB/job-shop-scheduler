"""Mesure le gain sur 50 ateliers (la01 à la05 x 10 jeux de dates), sans et avec nettoyage.

Usage : python scripts/benchmark.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jobshop.baseline import dispatch  # noqa: E402
from jobshop.data import load_orlib  # noqa: E402
from jobshop.metrics import check_feasible, gain_pct, summarize  # noqa: E402
from jobshop.solver import solve  # noqa: E402

INSTANCES = ["la01", "la02", "la03", "la04", "la05"]
SEEDS = range(10)
SCENARIOS = {"sans nettoyage": 0, "nettoyage 20": 20}


def main() -> None:
    rows = []
    for scenario, setup in SCENARIOS.items():
        for name in INSTANCES:
            for seed in SEEDS:
                instance = load_orlib(ROOT / "data" / "jobshop1.txt", name, seed)
                fcfs = dispatch(instance, "fcfs", setup)
                edd = dispatch(instance, "edd", setup)
                result = solve(instance, setup_time=setup, time_limit=20)
                for schedule in (fcfs, edd, result.schedule):
                    check_feasible(instance, schedule, setup)
                values = {
                    "fcfs": summarize(instance, fcfs),
                    "edd": summarize(instance, edd),
                    "cpsat": summarize(instance, result.schedule),
                }
                row = {
                    "scenario": scenario,
                    "instance": name,
                    "seed": seed,
                    "status": result.status,
                    "seconds": round(result.seconds, 2),
                }
                for method, summary in values.items():
                    for key, value in summary.items():
                        row[f"{method}_{key}"] = value
                best = values["cpsat"]["total_tardiness"]
                row["gain_vs_fcfs"] = gain_pct(values["fcfs"]["total_tardiness"], best)
                row["gain_vs_edd"] = gain_pct(values["edd"]["total_tardiness"], best)
                rows.append(row)
                print(
                    f"{scenario:15s} {name} seed={seed} {result.status:8s} "
                    f"fcfs={values['fcfs']['total_tardiness']:5d} "
                    f"edd={values['edd']['total_tardiness']:5d} cpsat={best:5d} "
                    f"({result.seconds:.1f}s)",
                    flush=True,
                )

    frame = pd.DataFrame(rows)
    frame.to_csv(ROOT / "docs" / "benchmark.csv", index=False)
    summary = frame.groupby("scenario").agg(
        ateliers=("seed", "size"),
        prouves_optimaux=("status", lambda s: int((s == "OPTIMAL").sum())),
        retard_fcfs=("fcfs_total_tardiness", "mean"),
        retard_edd=("edd_total_tardiness", "mean"),
        retard_cpsat=("cpsat_total_tardiness", "mean"),
        gain_median_vs_fcfs=("gain_vs_fcfs", "median"),
        gain_min_vs_fcfs=("gain_vs_fcfs", "min"),
        gain_max_vs_fcfs=("gain_vs_fcfs", "max"),
        gain_median_vs_edd=("gain_vs_edd", "median"),
        makespan_fcfs=("fcfs_makespan", "mean"),
        makespan_cpsat=("cpsat_makespan", "mean"),
        secondes_median=("seconds", "median"),
    )
    print(summary.T.to_string())
    summary.T.to_csv(ROOT / "docs" / "benchmark_summary.csv")


if __name__ == "__main__":
    main()
