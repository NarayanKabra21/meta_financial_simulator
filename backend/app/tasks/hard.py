from __future__ import annotations

import asyncio

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.env.financial_env import FinancialLifeEnv
from app.env.models import RunTaskResult


def run_hard_task(env: FinancialLifeEnv) -> RunTaskResult:
    env.reset()
    env.config.horizon_months = 36
    agent = LlamaFinancialAgent(timeout_seconds=2.0)

    event_flags = {
        "medical_emergency": False,
        "market_crash": False,
        "debt_managed": False,
    }

    initial_debt = env.state().debt
    initial_net_worth = env.state().net_worth
    total_reward = 0.0
    severe_drawdowns = 0

    while env.state().month < 36:
        state = env.state()
        decision = asyncio.run(agent.decide(state))
        action = validate_action(decision.action)
        step_result = env.step(action)
        total_reward += step_result.reward

        if step_result.info.get("event") in event_flags:
            event_flags[step_result.info["event"]] = True

        if env.state().debt < initial_debt * 0.85:
            event_flags["debt_managed"] = True

        if env.state().net_worth < initial_net_worth * 0.75:
            severe_drawdowns += 1

        if step_result.done:
            break

    final_state = env.state()
    achieved = sum(1 for ok in event_flags.values() if ok)
    event_score = achieved / 3.0
    debt_score = min(1.0, max(0.0, 1.0 - final_state.debt / 26000.0))
    growth_ratio = (final_state.net_worth - initial_net_worth) / max(abs(initial_net_worth), 1.0)
    growth_score = min(1.0, max(0.0, 0.5 + growth_ratio / 0.3))
    reward_score = max(0.0, min(1.0, 0.5 + (total_reward / max(final_state.month, 1)) / 3.0))
    stability_score = max(0.0, min(1.0, 1.0 - severe_drawdowns / max(final_state.month, 1)))

    score = (0.35 * event_score) + (0.25 * debt_score) + (0.2 * growth_score) + (0.1 * reward_score) + (0.1 * stability_score)

    return RunTaskResult(
        difficulty="hard",
        score=round(min(1.0, max(0.0, score)), 4),
        summary="Agent handles compounded shocks while preserving long-run net-worth quality",
        final_state=final_state,
    )
