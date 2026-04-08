from __future__ import annotations

from typing import List

from app.env.models import ActionType, DecisionExplanation, FinancialState
from app.scenarios import ScenarioSpec


def _risk_signals(state: FinancialState) -> List[str]:
    signals: List[str] = []
    if state.debt > state.balance * 1.2:
        signals.append("Debt is materially larger than liquid balance.")
    if state.emergency_risk > 0.2 and not state.has_insurance:
        signals.append("Emergency risk is elevated and there is no insurance buffer.")
    if state.market_trend < 0:
        signals.append("Market conditions are negative, so investment timing is weak.")
    if state.monthly_income < state.expenses:
        signals.append("Monthly income does not fully cover baseline expenses.")
    if state.credit_score < 650:
        signals.append("Credit score is already below a comfortable prime threshold.")
    return signals


def explain_decision(
    state: FinancialState,
    action: ActionType,
    reason: str,
    scenario: ScenarioSpec | None = None,
) -> DecisionExplanation:
    signals = _risk_signals(state)
    tradeoffs: List[str] = []
    profit_strategy: List[str] = []
    next_best_actions: List[str] = []

    if action == ActionType.PAY_DEBT:
        tradeoffs.append("Reduces interest drag, but it keeps less cash available for shocks.")
        profit_strategy.extend(
            [
                "Cut recurring interest expense to improve future net-worth compounding.",
                "Improve credit trajectory to retain lower-cost financing options.",
            ]
        )
        next_best_actions.extend(["buy_insurance", "save_money"])
        summary = "The agent prioritised balance-sheet repair to lower debt pressure."
    elif action == ActionType.BUY_INSURANCE:
        tradeoffs.append("Cuts cash today, but improves resilience if a shock lands next month.")
        profit_strategy.extend(
            [
                "Pay a small premium now to avoid large emergency drawdowns later.",
                "Protect capital so future investment contributions are less disrupted.",
            ]
        )
        next_best_actions.extend(["save_money", "pay_debt"])
        summary = "The agent prioritised downside protection because the scenario looks fragile."
    elif action == ActionType.INVEST_STOCK:
        tradeoffs.append("Seeks higher upside, but increases exposure to market drawdowns.")
        profit_strategy.extend(
            [
                "Deploy excess liquidity into growth assets when risk signals are acceptable.",
                "Compound market returns to accelerate net worth expansion.",
            ]
        )
        next_best_actions.extend(["save_money", "pay_debt"])
        summary = "The agent leaned into growth because liquidity and risk signals looked acceptable."
    elif action == ActionType.TAKE_LOAN:
        tradeoffs.append("Adds immediate liquidity, but raises long-run interest burden.")
        profit_strategy.extend(
            [
                "Use temporary leverage to avoid short-term insolvency and preserve continuity.",
                "Intend to refinance risk by shifting to debt reduction in later steps.",
            ]
        )
        next_best_actions.extend(["pay_debt", "save_money"])
        summary = "The agent chose leverage to stabilize cash flow, accepting future debt pressure."
    elif action == ActionType.SPEND_LUXURY:
        tradeoffs.append("Improves present utility, but weakens future resilience.")
        profit_strategy.extend(
            [
                "This move does not maximize long-term profit and is generally a low-priority action.",
            ]
        )
        next_best_actions.extend(["save_money", "buy_insurance"])
        summary = "The agent spent on non-essential consumption despite the opportunity cost."
    else:
        tradeoffs.append("Adds liquidity discipline, but may be conservative if growth conditions improve.")
        profit_strategy.extend(
            [
                "Build liquid buffer to reduce forced borrowing and improve optionality.",
                "Preserve cash for opportunistic investing during favorable market windows.",
            ]
        )
        next_best_actions.extend(["invest_stock", "pay_debt"])
        summary = "The agent protected cash to keep optionality open."

    if scenario:
        signals.append(f"Scenario focus: {scenario.focus}.")
        tradeoffs.append(f"Scenario target action was {scenario.recommended_action.value}.")

    if reason:
        tradeoffs.append(f"Model rationale: {reason}")

    confidence = 0.55
    if action in {ActionType.PAY_DEBT, ActionType.BUY_INSURANCE, ActionType.SAVE_MONEY} and signals:
        confidence += 0.18
    if action == ActionType.INVEST_STOCK and state.market_trend > 0:
        confidence += 0.1
    if scenario and action == scenario.recommended_action:
        confidence += 0.12

    return DecisionExplanation(
        summary=summary,
        signals=signals[:5],
        tradeoffs=tradeoffs[:4],
        profit_strategy=profit_strategy[:4],
        confidence=round(min(0.95, confidence), 2),
        next_best_actions=next_best_actions[:3],
    )
