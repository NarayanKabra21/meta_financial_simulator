from __future__ import annotations

from statistics import mean

from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv
from app.tasks.easy import run_easy_task
from app.tasks.hard import run_hard_task
from app.tasks.medium import run_medium_task


def main() -> None:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=36, seed=7))
    easy = run_easy_task(env).score
    medium = run_medium_task(env).score
    hard = run_hard_task(env).score

    aggregate = mean([easy, medium, hard])
    print(f"EASY={easy:.4f} MEDIUM={medium:.4f} HARD={hard:.4f} AGGREGATE={aggregate:.4f}")

    if aggregate < 0.25:
        raise SystemExit("Evaluation failed: aggregate score below threshold")


if __name__ == "__main__":
    main()
