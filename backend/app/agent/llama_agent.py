from __future__ import annotations

import os
import logging
from collections import deque
from typing import Optional

import httpx

from app.agent.action_parser import parse_agent_output, safe_action_fallback
from app.agent.prompt_builder import build_agent_prompt
from app.env.models import ActionType, AgentDecision, FinancialState

logger = logging.getLogger(__name__)


class LlamaFinancialAgent:
    def __init__(self, base_url: str | None = None, model: str = "llama3", timeout_seconds: float = 30.0) -> None:
        base_url = base_url or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._memory = deque(maxlen=5)

    def _memory_context(self) -> str:
        if not self._memory:
            return ""
        return "\n".join(self._memory)

    def _score_action_for_profit(self, state: FinancialState, action: ActionType) -> float:
        # Risk-adjusted objective: increase net worth while controlling downside and debt drag.
        score = 0.0

        debt_ratio = state.debt / max(state.balance, 1.0)
        can_take_risk = state.balance > 2200 and state.emergency_risk < 0.2
        recent_net_worth = [record.net_worth for record in state.history[-4:]]
        volatility = 0.0
        if len(recent_net_worth) >= 2:
            diffs = [abs(recent_net_worth[idx] - recent_net_worth[idx - 1]) for idx in range(1, len(recent_net_worth))]
            volatility = sum(diffs) / len(diffs)
        stability_mode = volatility > 850

        if action == ActionType.PAY_DEBT:
            score += 0.5 + min(0.45, debt_ratio * 0.25)
            if state.debt > 9000:
                score += 0.2
            if stability_mode:
                score += 0.18
        elif action == ActionType.INVEST_STOCK:
            score += 0.45 + max(-0.2, min(0.25, state.market_trend * 3.0))
            if can_take_risk:
                score += 0.15
            if debt_ratio > 1.3:
                score -= 0.2
            if stability_mode:
                score -= 0.24
        elif action == ActionType.SAVE_MONEY:
            score += 0.4
            if state.balance < 1800:
                score += 0.25
            if stability_mode:
                score += 0.14
        elif action == ActionType.BUY_INSURANCE:
            score += 0.35
            if not state.has_insurance and state.emergency_risk > 0.2:
                score += 0.35
            if stability_mode and not state.has_insurance:
                score += 0.1
        elif action == ActionType.TAKE_LOAN:
            score += 0.1
            if state.balance < 800 and state.monthly_income > state.expenses:
                score += 0.2
            if debt_ratio > 1.1:
                score -= 0.25
            if stability_mode:
                score -= 0.2
        elif action == ActionType.SPEND_LUXURY:
            score -= 0.25
            if state.balance > 12000 and debt_ratio < 0.35:
                score += 0.1
            if stability_mode:
                score -= 0.2

        return score

    def _optimize_decision(self, state: FinancialState, model_decision: AgentDecision) -> AgentDecision:
        action_scores = {action: self._score_action_for_profit(state, action) for action in ActionType}
        best_action = max(action_scores, key=action_scores.get)
        chosen_score = action_scores[model_decision.action]
        best_score = action_scores[best_action]

        # If model choice is materially weaker, override with a safer/higher expected value action.
        if best_score - chosen_score >= 0.22:
            return AgentDecision(
                action=best_action,
                reason=(
                    f"{model_decision.reason} | Optimizer override: switched to {best_action.value} "
                    "for stronger risk-adjusted profit and balance-sheet quality."
                ),
            )
        return model_decision

    async def decide(self, state: FinancialState) -> AgentDecision:
        prompt = build_agent_prompt(state, memory_context=self._memory_context())
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
            "format": "json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(f"{self.base_url}/api/generate", json=payload)
                response.raise_for_status()
                data = response.json()
                raw_content: Optional[str] = data.get("response")
                if not raw_content:
                    raise ValueError("Ollama returned empty response")
                decision = parse_agent_output(raw_content)
                decision = self._optimize_decision(state, decision)
                self._memory.append(
                    f"Month {state.month}: action={decision.action.value}, debt={state.debt:.2f}, net_worth={state.net_worth:.2f}"
                )
                return decision
        except Exception as exc:
            logger.warning("Agent fallback activated due to error: %s", exc)
            fallback_action = safe_action_fallback(
                balance=state.balance,
                debt=state.debt,
                emergency_risk=state.emergency_risk,
            )
            self._memory.append(
                f"Month {state.month}: fallback_action={fallback_action.value}, debt={state.debt:.2f}, net_worth={state.net_worth:.2f}"
            )
            return AgentDecision(action=fallback_action, reason="Fallback policy due to model/output error")


def validate_action(action: ActionType) -> ActionType:
    if action not in set(ActionType):
        raise ValueError("Action is not in allowed action space")
    return action
