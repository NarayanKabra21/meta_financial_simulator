from __future__ import annotations

import json
from typing import Any, Dict

from app.env.models import ActionType, AgentDecision


def parse_agent_output(output: str) -> AgentDecision:
    cleaned = output.strip()
    payload: Dict[str, Any] = json.loads(cleaned)
    action = ActionType(payload["action"])
    reason = str(payload.get("reason", "No reason provided"))
    return AgentDecision(action=action, reason=reason)


def safe_action_fallback(balance: float, debt: float, emergency_risk: float) -> ActionType:
    if debt > balance * 1.2:
        return ActionType.PAY_DEBT
    if emergency_risk > 0.25:
        return ActionType.BUY_INSURANCE
    if balance < 1500:
        return ActionType.SAVE_MONEY
    return ActionType.INVEST_STOCK
