from __future__ import annotations

import sys
from pathlib import Path
from statistics import mean

# Ensure `app` package is importable when this file is executed as a script.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv
from app.tasks.easy import run_easy_task
from app.tasks.hard import run_hard_task
from app.tasks.medium import run_medium_task


def run_once(seed: int) -> tuple[float, float, float, float]:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=36, seed=seed))
    easy = run_easy_task(env).score
    medium = run_medium_task(env).score
    hard = run_hard_task(env).score
    aggregate = mean([easy, medium, hard])
    return easy, medium, hard, aggregate


def main() -> None:
    seeds = [7, 11, 19, 23, 31]
    runs = [run_once(seed) for seed in seeds]

    easy_mean = mean(row[0] for row in runs)
    medium_mean = mean(row[1] for row in runs)
    hard_mean = mean(row[2] for row in runs)
    aggregate_mean = mean(row[3] for row in runs)

    print(f"seeds={seeds}")
    print(f"easy_mean={easy_mean:.4f} medium_mean={medium_mean:.4f} hard_mean={hard_mean:.4f} aggregate_mean={aggregate_mean:.4f}")

    if aggregate_mean < 0.25:
        raise SystemExit("Baseline inference failed: aggregate_mean below threshold")


if __name__ == "__main__":
    main()
