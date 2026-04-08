from __future__ import annotations

import copy
import logging
import os
import random
from dataclasses import dataclass
from typing import Dict, Optional

from app.env.market_data import LiveMarketDataProvider
from app.env.models import ActionRecord, ActionType, FinancialEvent, FinancialState, StepResult, TransactionBreakdown
from app.env.reward import calculate_reward

logger = logging.getLogger(__name__)


@dataclass
class EnvironmentConfig:
    horizon_months: int = 36
    seed: Optional[int] = None
    stock_symbol: str = "AAPL"


class FinancialLifeEnv:
    def __init__(self, config: Optional[EnvironmentConfig] = None) -> None:
        self.config = config or EnvironmentConfig()
        self.config.stock_symbol = os.environ.get("MARKET_SYMBOL", self.config.stock_symbol)
        self._random = random.Random(self.config.seed)
        self._state = FinancialState()
        self._market_data = LiveMarketDataProvider()

    def reset(self) -> FinancialState:
        self._state = FinancialState()
        logger.info("Environment reset")
        return copy.deepcopy(self._state)

    def load_state(self, state: FinancialState) -> FinancialState:
        self._state = copy.deepcopy(state)
        logger.info("Environment loaded with scenario state")
        return copy.deepcopy(self._state)

    def state(self) -> FinancialState:
        return copy.deepcopy(self._state)

    def _sample_event(self, month: int) -> FinancialEvent:
        event_roll = self._random.random()
        if event_roll < 0.08:
            impact = self._random.uniform(1200, 3500)
            return FinancialEvent(month=month, event_type="medical_emergency", impact=impact, note="Unexpected medical cost")
        if event_roll < 0.13:
            impact = self._random.uniform(0.35, 0.7)
            return FinancialEvent(month=month, event_type="job_loss", impact=impact, note="Temporary income reduction")
        if event_roll < 0.18:
            impact = self._random.uniform(0.08, 0.22)
            return FinancialEvent(month=month, event_type="market_crash", impact=impact, note="Portfolio drawdown")
        return FinancialEvent(month=month, event_type="none", impact=0.0, note="No major event")

    def _apply_monthly_financial_dynamics(self, action: ActionType) -> Dict[str, float]:
        prev = copy.deepcopy(self._state)
        event = self._sample_event(self._state.month + 1)

        monthly_income = self._state.monthly_income
        risk_penalty = 0.0
        missed_emergency_penalty = 0.0
        transaction = TransactionBreakdown(
            starting_balance=prev.balance,
            starting_debt=prev.debt,
            starting_investments=prev.investments,
            income_added=0.0,
            expenses_paid=0.0,
            debt_interest_charged=0.0,
            invested_amount=0.0,
            debt_paid=0.0,
            loan_cash_received=0.0,
            loan_debt_added=0.0,
            luxury_spend=0.0,
            insurance_premium=0.0,
            emergency_cost=0.0,
            market_crash_loss=0.0,
            investment_return=0.0,
        )

        if event.event_type == "job_loss":
            monthly_income *= 1.0 - event.impact
            self._state.credit_score = max(300, self._state.credit_score - 15)

        market_snapshot = self._market_data.get_snapshot(self.config.stock_symbol)
        live_market_return = market_snapshot.daily_return if market_snapshot else 0.0
        random_market_return = self._random.uniform(-0.02, 0.025)
        blended_market_return = (live_market_return * 0.7) + (random_market_return * 0.3)
        smoothed_market_return = (self._state.market_trend * 0.6) + (blended_market_return * 0.4)
        self._state.market_trend = max(-0.035, min(0.04, smoothed_market_return))
        investment_return = self._state.investments * self._state.market_trend
        transaction.investment_return = round(investment_return, 2)
        transaction.live_market_return = round(live_market_return, 5)
        transaction.live_market_price = round(market_snapshot.price, 2) if market_snapshot else 0.0
        transaction.market_data_source = market_snapshot.source if market_snapshot else "simulated"

        # Debt interest is charged monthly.
        debt_interest = self._state.debt * 0.015
        self._state.debt += debt_interest
        transaction.debt_interest_charged = round(debt_interest, 2)

        self._state.balance += monthly_income - self._state.expenses
        transaction.income_added = round(monthly_income, 2)
        transaction.expenses_paid = round(self._state.expenses, 2)

        if action == ActionType.SAVE_MONEY:
            self._state.balance += 300
            self._state.credit_score = min(850, self._state.credit_score + 3)
        elif action == ActionType.INVEST_STOCK:
            debt_ratio = self._state.debt / max(self._state.balance, 1.0)
            investment_weight = 0.16
            if debt_ratio > 1.2 or self._state.emergency_risk > 0.22:
                investment_weight = 0.08
            elif self._state.market_trend > 0.015 and debt_ratio < 0.9:
                investment_weight = 0.2
            amount = min(self._state.balance * investment_weight, 900)
            self._state.balance -= amount
            self._state.investments += amount
            transaction.invested_amount = round(amount, 2)
            risk_penalty += 0.01 if self._state.market_trend >= 0 else 0.035
        elif action == ActionType.PAY_DEBT:
            pay_ratio = 0.35
            if self._state.debt > self._state.balance * 1.4:
                pay_ratio = 0.45
            pay_amount = min(self._state.balance * pay_ratio, self._state.debt)
            self._state.balance -= pay_amount
            self._state.debt -= pay_amount
            transaction.debt_paid = round(pay_amount, 2)
            self._state.credit_score = min(850, self._state.credit_score + 8)
        elif action == ActionType.TAKE_LOAN:
            self._state.balance += 2500
            self._state.debt += 2800
            transaction.loan_cash_received = 2500.0
            transaction.loan_debt_added = 2800.0
            self._state.credit_score = max(300, self._state.credit_score - 20)
            risk_penalty += 0.07
        elif action == ActionType.SPEND_LUXURY:
            spend = min(900, self._state.balance)
            self._state.balance -= spend
            transaction.luxury_spend = round(spend, 2)
            self._state.credit_score = max(300, self._state.credit_score - 10)
            risk_penalty += 0.1
        elif action == ActionType.BUY_INSURANCE:
            premium = 180
            self._state.balance -= premium
            transaction.insurance_premium = float(premium)
            self._state.has_insurance = True
            self._state.credit_score = min(850, self._state.credit_score + 2)

        self._state.investments += investment_return

        if event.event_type == "medical_emergency":
            emergency_cost = event.impact
            if self._state.has_insurance:
                emergency_cost *= 0.4
            else:
                missed_emergency_penalty += 0.15
            self._state.balance -= emergency_cost
            transaction.emergency_cost = round(emergency_cost, 2)
            self._state.credit_score = max(300, self._state.credit_score - 12)
        elif event.event_type == "market_crash":
            crash_loss = self._state.investments * event.impact
            self._state.investments -= crash_loss
            transaction.market_crash_loss = round(crash_loss, 2)
            if action == ActionType.INVEST_STOCK:
                risk_penalty += 0.1

        self._state.emergency_risk = min(0.6, max(0.02, self._state.emergency_risk + self._random.uniform(-0.02, 0.03)))
        self._state.month += 1

        reward = calculate_reward(
            previous_state=prev,
            current_state=self._state,
            current_action=action,
            risk_penalty=risk_penalty,
            missed_emergency_penalty=missed_emergency_penalty,
        )

        transaction.ending_balance = round(self._state.balance, 2)
        transaction.ending_debt = round(self._state.debt, 2)
        transaction.ending_investments = round(self._state.investments, 2)
        transaction.balance_delta = round(self._state.balance - prev.balance, 2)
        transaction.debt_delta = round(self._state.debt - prev.debt, 2)
        transaction.investments_delta = round(self._state.investments - prev.investments, 2)
        transaction.net_worth_delta = round(self._state.net_worth - prev.net_worth, 2)

        action_record = ActionRecord(
            month=self._state.month,
            action=action,
            reward=reward,
            net_worth=round(self._state.net_worth, 2),
            balance=round(self._state.balance, 2),
            investments=round(self._state.investments, 2),
            debt=round(self._state.debt, 2),
            credit_score=self._state.credit_score,
            event=event if event.event_type != "none" else None,
            transaction=transaction,
        )
        self._state.history.append(action_record)

        done = self._state.month >= self.config.horizon_months or self._state.net_worth < -10000

        info = {
            "event": event.event_type,
            "note": event.note,
            "net_worth": f"{self._state.net_worth:.2f}",
            "market_symbol": self.config.stock_symbol,
            "market_source": transaction.market_data_source,
            "live_market_return": f"{transaction.live_market_return:.5f}",
            "live_market_price": f"{transaction.live_market_price:.2f}",
        }

        return {
            "reward": reward,
            "done": done,
            "info": info,
            "transaction": transaction,
        }

    def step(self, action: ActionType) -> StepResult:
        if not isinstance(action, ActionType):
            raise ValueError("Invalid action type")

        dynamics = self._apply_monthly_financial_dynamics(action)
        logger.info(
            "Step complete month=%s action=%s reward=%s net_worth=%.2f",
            self._state.month,
            action.value,
            dynamics["reward"],
            self._state.net_worth,
        )

        return StepResult(
            state=copy.deepcopy(self._state),
            reward=float(dynamics["reward"]),
            done=bool(dynamics["done"]),
            info=dynamics["info"],
            transaction=dynamics.get("transaction"),
        )
