from __future__ import annotations

from typing import Iterable

from app.env.models import ActionType, ActionRecord, FinancialState


SEQUENCE_PENALTIES = {
    (ActionType.TAKE_LOAN, ActionType.SPEND_LUXURY): 0.12,
    (ActionType.TAKE_LOAN, ActionType.INVEST_STOCK): 0.08,
    (ActionType.SPEND_LUXURY, ActionType.SPEND_LUXURY): 0.1,
}


def _bad_sequence_penalty(history: Iterable[ActionRecord], current_action: ActionType) -> float:
    history_list = list(history)
    if not history_list:
        return 0.0

    previous_action = history_list[-1].action
    return SEQUENCE_PENALTIES.get((previous_action, current_action), 0.0)


def calculate_reward(
    previous_state: FinancialState,
    current_state: FinancialState,
    current_action: ActionType,
    risk_penalty: float,
    missed_emergency_penalty: float,
) -> float:
    previous_net_worth = previous_state.net_worth
    current_net_worth = current_state.net_worth

    # Normalize growth by baseline worth to keep reward stable over long horizons.
    baseline = max(abs(previous_net_worth), 1.0)
    net_worth_growth = (current_net_worth - previous_net_worth) / baseline

    debt_component = current_state.debt / max(current_state.balance + current_state.investments + 1.0, 1.0)
    credit_component = current_state.credit_score / 100.0

    sequence_penalty = _bad_sequence_penalty(previous_state.history, current_action)

    reward = (
        (net_worth_growth * 0.5)
        + (credit_component * 0.2)
        - (debt_component * 0.3)
        - risk_penalty
        - missed_emergency_penalty
        - sequence_penalty
    )

    # Discourage unstable capital trajectories with large month-over-month swings.
    net_worth_volatility = abs(net_worth_growth)
    if net_worth_volatility > 0.12:
        reward -= min(0.18, (net_worth_volatility - 0.12) * 0.6)

    # Small partial reward for keeping a cash safety buffer.
    if current_state.balance > (current_state.expenses * 1.5):
        reward += 0.05

    # Discourage near-bankrupt states aggressively.
    if current_state.net_worth < -2000:
        reward -= 0.15

    return round(float(reward), 4)
