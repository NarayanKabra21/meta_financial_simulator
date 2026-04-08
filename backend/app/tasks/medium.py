from __future__ import annotations

import asyncio

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.env.financial_env import FinancialLifeEnv
from app.env.models import RunTaskResult


def run_medium_task(env: FinancialLifeEnv) -> RunTaskResult:
    env.reset()
    env.config.horizon_months = 24
    agent = LlamaFinancialAgent(timeout_seconds=2.0)

    initial_net_worth = env.state().net_worth
    total_reward = 0.0
    downside_months = 0

    for _ in range(24):
        state = env.state()
        decision = asyncio.run(agent.decide(state))
        action = validate_action(decision.action)
        result = env.step(action)
        total_reward += result.reward
        if env.state().net_worth < initial_net_worth * 0.85:
            downside_months += 1
        if result.done:
            break

    final_state = env.state()
    growth_ratio = (final_state.net_worth - initial_net_worth) / max(abs(initial_net_worth), 1.0)
    growth_score = min(1.0, max(0.0, growth_ratio / 0.22))
    debt_score = min(1.0, max(0.0, 1.0 - final_state.debt / 22000.0))
    reward_score = max(0.0, min(1.0, 0.5 + (total_reward / max(final_state.month, 1)) / 3.0))
    stability_score = max(0.0, min(1.0, 1.0 - (downside_months / max(final_state.month, 1))))

    score = (0.4 * growth_score) + (0.25 * debt_score) + (0.2 * stability_score) + (0.15 * reward_score)

    return RunTaskResult(
        difficulty="medium",
        score=round(min(1.0, max(0.0, score)), 4),
        summary="Agent balances growth and resilience over 24 months with partial-progress grading",
        final_state=final_state,
    )
