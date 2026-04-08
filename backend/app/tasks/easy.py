from __future__ import annotations

import asyncio

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.env.financial_env import FinancialLifeEnv
from app.env.models import RunTaskResult


def run_easy_task(env: FinancialLifeEnv) -> RunTaskResult:
    env.reset()
    env.config.horizon_months = 12
    agent = LlamaFinancialAgent(timeout_seconds=2.0)

    total_reward = 0.0
    insurance_month = None

    done = False
    while not done and env.state().month < 12:
        state = env.state()
        decision = asyncio.run(agent.decide(state))
        action = validate_action(decision.action)
        step_result = env.step(action)
        total_reward += step_result.reward
        if state.has_insurance and insurance_month is None:
            insurance_month = state.month
        done = step_result.done

    final_state = env.state()
    survivability = 1.0 if final_state.net_worth > -2500 else max(0.0, (final_state.net_worth + 8000) / 5500)
    debt_quality = max(0.0, min(1.0, 1.0 - (final_state.debt / 18000.0)))
    reward_quality = max(0.0, min(1.0, 0.5 + (total_reward / max(final_state.month, 1)) / 3.0))
    insurance_bonus = 1.0 if final_state.has_insurance else 0.4
    if insurance_month is not None and insurance_month <= 6:
        insurance_bonus = 1.0

    score = (0.45 * survivability) + (0.25 * debt_quality) + (0.2 * reward_quality) + (0.1 * insurance_bonus)
    return RunTaskResult(
        difficulty="easy",
        score=round(min(1.0, max(0.0, score)), 4),
        summary="Agent keeps household solvent with basic risk controls over 12 months",
        final_state=final_state,
    )
