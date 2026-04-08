from __future__ import annotations

from app.env.models import FinancialState

VALID_ACTIONS = [
    "save_money",
    "invest_stock",
    "pay_debt",
    "take_loan",
    "spend_luxury",
    "buy_insurance",
]


def build_agent_prompt(state: FinancialState, memory_context: str = "") -> str:
    memory_block = f"\nRecent memory:\n{memory_context}\n" if memory_context else ""
    return f"""
You are an autonomous financial planning agent in a simulation.
Objective:
1) Maximize net worth
2) Maintain financial stability
3) Minimize risk and debt growth

Current state:
- month: {state.month}
- balance: {state.balance:.2f}
- monthly_income: {state.monthly_income:.2f}
- expenses: {state.expenses:.2f}
- debt: {state.debt:.2f}
- credit_score: {state.credit_score}
- investments: {state.investments:.2f}
- market_trend: {state.market_trend:.4f}
- emergency_risk: {state.emergency_risk:.4f}
- has_insurance: {state.has_insurance}
- net_worth: {state.net_worth:.2f}
{memory_block}

Constraints:
- Choose ONLY one action from: {', '.join(VALID_ACTIONS)}
- Output JSON only, format: {{"action": "<valid_action>", "reason": "<short reason>"}}
- Do not include markdown or extra text.
""".strip()
