from __future__ import annotations

import asyncio
import csv
import json
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Dict, List

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv


@dataclass
class Scenario:
    name: str
    horizon: int
    balance: float
    income: float
    expenses: float
    debt: float
    credit_score: int
    investments: float
    emergency_risk: float


SCENARIOS: List[Scenario] = [
    Scenario(
        name="baseline_stability",
        horizon=24,
        balance=5000,
        income=4500,
        expenses=3000,
        debt=6000,
        credit_score=680,
        investments=1500,
        emergency_risk=0.10,
    ),
    Scenario(
        name="high_debt_pressure",
        horizon=24,
        balance=2500,
        income=4200,
        expenses=3300,
        debt=15000,
        credit_score=610,
        investments=800,
        emergency_risk=0.14,
    ),
    Scenario(
        name="growth_friendly_market",
        horizon=24,
        balance=7000,
        income=5200,
        expenses=3000,
        debt=5000,
        credit_score=700,
        investments=3500,
        emergency_risk=0.08,
    ),
    Scenario(
        name="crisis_prone_household",
        horizon=24,
        balance=1800,
        income=3600,
        expenses=3200,
        debt=11000,
        credit_score=590,
        investments=500,
        emergency_risk=0.22,
    ),
]


def _apply_scenario(env: FinancialLifeEnv, scenario: Scenario) -> None:
    env.reset()
    state = env._state
    state.balance = scenario.balance
    state.monthly_income = scenario.income
    state.expenses = scenario.expenses
    state.debt = scenario.debt
    state.credit_score = scenario.credit_score
    state.investments = scenario.investments
    state.emergency_risk = scenario.emergency_risk


async def run_single_episode(agent: LlamaFinancialAgent, scenario: Scenario, seed: int) -> Dict[str, float | int | str]:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=scenario.horizon, seed=seed))
    _apply_scenario(env, scenario)

    total_reward = 0.0
    fallback_steps = 0
    event_counts = {
        "medical_emergency": 0,
        "job_loss": 0,
        "market_crash": 0,
    }

    done = False
    while not done:
        current_state = env.state()
        decision = await agent.decide(current_state)
        action = validate_action(decision.action)

        if "Fallback policy" in decision.reason:
            fallback_steps += 1

        result = env.step(action)
        total_reward += result.reward

        event_name = result.info.get("event")
        if event_name in event_counts:
            event_counts[event_name] += 1

        done = result.done

    final_state = env.state()
    bankrupt = 1 if final_state.net_worth < -10000 else 0

    return {
        "scenario": scenario.name,
        "seed": seed,
        "months": final_state.month,
        "final_net_worth": round(final_state.net_worth, 2),
        "final_balance": round(final_state.balance, 2),
        "final_debt": round(final_state.debt, 2),
        "final_credit_score": final_state.credit_score,
        "total_reward": round(total_reward, 4),
        "avg_reward_per_month": round(total_reward / max(final_state.month, 1), 4),
        "fallback_steps": fallback_steps,
        "medical_emergency_events": event_counts["medical_emergency"],
        "job_loss_events": event_counts["job_loss"],
        "market_crash_events": event_counts["market_crash"],
        "bankrupt": bankrupt,
    }


def _aggregate(rows: List[Dict[str, float | int | str]]) -> Dict[str, object]:
    by_scenario: Dict[str, List[Dict[str, float | int | str]]] = {}
    for row in rows:
        by_scenario.setdefault(str(row["scenario"]), []).append(row)

    def _summarize(group: List[Dict[str, float | int | str]]) -> Dict[str, float]:
        return {
            "runs": float(len(group)),
            "avg_final_net_worth": round(mean(float(x["final_net_worth"]) for x in group), 2),
            "avg_final_debt": round(mean(float(x["final_debt"]) for x in group), 2),
            "avg_credit_score": round(mean(float(x["final_credit_score"]) for x in group), 2),
            "avg_total_reward": round(mean(float(x["total_reward"]) for x in group), 4),
            "avg_fallback_steps": round(mean(float(x["fallback_steps"]) for x in group), 2),
            "bankruptcy_rate": round(mean(float(x["bankrupt"]) for x in group), 4),
            "avg_medical_events": round(mean(float(x["medical_emergency_events"]) for x in group), 2),
            "avg_job_loss_events": round(mean(float(x["job_loss_events"]) for x in group), 2),
            "avg_market_crash_events": round(mean(float(x["market_crash_events"]) for x in group), 2),
        }

    summary = {
        "overall": _summarize(rows),
        "scenarios": {name: _summarize(group) for name, group in by_scenario.items()},
    }
    return summary


def _write_csv(path: Path, rows: List[Dict[str, float | int | str]]) -> None:
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_markdown_report(path: Path, summary: Dict[str, object]) -> None:
    overall = summary["overall"]
    scenarios = summary["scenarios"]

    lines = [
        "# FinAgent Multi-Environment Analysis Report",
        "",
        "## Experiment Setup",
        "- Agent: Ollama llama3 via `LlamaFinancialAgent`",
        "- Temperature: 0",
        "- Environments: 120 total (4 scenarios x 30 seeds)",
        "- Horizon: 24 months per run",
        "",
        "## Overall Metrics",
        f"- Avg final net worth: {overall['avg_final_net_worth']}",
        f"- Avg final debt: {overall['avg_final_debt']}",
        f"- Avg credit score: {overall['avg_credit_score']}",
        f"- Avg total reward: {overall['avg_total_reward']}",
        f"- Avg fallback steps: {overall['avg_fallback_steps']}",
        f"- Bankruptcy rate: {overall['bankruptcy_rate']}",
        "",
        "## Scenario Breakdown",
    ]

    for name, data in scenarios.items():
        lines.extend(
            [
                f"### {name}",
                f"- Avg final net worth: {data['avg_final_net_worth']}",
                f"- Avg final debt: {data['avg_final_debt']}",
                f"- Avg credit score: {data['avg_credit_score']}",
                f"- Avg total reward: {data['avg_total_reward']}",
                f"- Avg fallback steps: {data['avg_fallback_steps']}",
                f"- Bankruptcy rate: {data['bankruptcy_rate']}",
                f"- Avg medical emergencies: {data['avg_medical_events']}",
                f"- Avg job losses: {data['avg_job_loss_events']}",
                f"- Avg market crashes: {data['avg_market_crash_events']}",
                "",
            ]
        )

    lines.extend(
        [
            "## Interpretation",
            "- Higher final net worth and lower debt indicate stronger long-term policy quality.",
            "- Higher fallback steps indicate LLM/API unavailability or parse instability.",
            "- Bankruptcy rate close to 0 suggests robust risk management under stochastic events.",
        ]
    )

    path.write_text("\n".join(lines), encoding="utf-8")


async def main() -> None:
    output_dir = Path("backend/reports")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Keep benchmark responsive when local Ollama is unavailable.
    agent = LlamaFinancialAgent(timeout_seconds=2.0)
    rows: List[Dict[str, float | int | str]] = []

    seeds_per_scenario = 30
    total_runs = len(SCENARIOS) * seeds_per_scenario
    run_idx = 0
    checkpoint_every = 10
    started_at = time.perf_counter()

    print("=" * 72)
    print("Starting FinAgent multi-environment benchmark")
    print(f"Scenarios: {len(SCENARIOS)} | Seeds per scenario: {seeds_per_scenario} | Total runs: {total_runs}")
    print("Highlights: progress, ETA, fallback behavior, and scenario-level outcomes")
    print("=" * 72)

    for scenario in SCENARIOS:
        scenario_start = time.perf_counter()
        scenario_rows_before = len(rows)
        print(f"\n[SCENARIO START] {scenario.name} (horizon={scenario.horizon} months)")
        for seed in range(1, seeds_per_scenario + 1):
            run_idx += 1
            run_started = time.perf_counter()

            print(
                f"[RUN {run_idx:03d}/{total_runs}] scenario={scenario.name} seed={seed:02d} ...",
                flush=True,
            )

            row = await run_single_episode(agent=agent, scenario=scenario, seed=seed)
            rows.append(row)

            run_elapsed = time.perf_counter() - run_started
            print(
                (
                    f"  -> done months={row['months']} net_worth={row['final_net_worth']} "
                    f"reward={row['total_reward']} fallback_steps={row['fallback_steps']} "
                    f"bankrupt={row['bankrupt']} ({run_elapsed:.2f}s)"
                ),
                flush=True,
            )

            if run_idx % checkpoint_every == 0 or run_idx == total_runs:
                elapsed = time.perf_counter() - started_at
                avg_per_run = elapsed / max(run_idx, 1)
                remaining = total_runs - run_idx
                eta_seconds = remaining * avg_per_run
                print(
                    (
                        f"[CHECKPOINT] completed={run_idx}/{total_runs} ({(run_idx / total_runs) * 100:.1f}%) "
                        f"elapsed={elapsed:.1f}s eta~{eta_seconds:.1f}s"
                    ),
                    flush=True,
                )

        scenario_rows = rows[scenario_rows_before:]
        scenario_elapsed = time.perf_counter() - scenario_start
        scenario_avg_net_worth = round(mean(float(x["final_net_worth"]) for x in scenario_rows), 2)
        scenario_avg_reward = round(mean(float(x["total_reward"]) for x in scenario_rows), 4)
        scenario_bankruptcy_rate = round(mean(float(x["bankrupt"]) for x in scenario_rows), 4)
        scenario_avg_fallback = round(mean(float(x["fallback_steps"]) for x in scenario_rows), 2)
        print(
            (
                f"[SCENARIO DONE] {scenario.name} in {scenario_elapsed:.1f}s | "
                f"avg_net_worth={scenario_avg_net_worth} avg_reward={scenario_avg_reward} "
                f"bankruptcy_rate={scenario_bankruptcy_rate} avg_fallback_steps={scenario_avg_fallback}"
            ),
            flush=True,
        )

    summary = _aggregate(rows)

    csv_path = output_dir / "agent_simulation_results.csv"
    json_path = output_dir / "agent_simulation_summary.json"
    md_path = output_dir / "analysis_report.md"

    _write_csv(csv_path, rows)
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _write_markdown_report(md_path, summary)

    total_elapsed = time.perf_counter() - started_at
    print("\n" + "=" * 72)
    print(f"Benchmark complete in {total_elapsed:.2f}s")
    print("=" * 72)
    print(f"Saved raw results: {csv_path}")
    print(f"Saved summary: {json_path}")
    print(f"Saved report: {md_path}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
