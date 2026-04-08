from __future__ import annotations

from typing import Dict, List

from pydantic import BaseModel, Field

from app.env.models import ActionType, FinancialState


class ScenarioSpec(BaseModel):
    id: str
    title: str
    description: str
    focus: str
    recommended_action: ActionType
    horizon_months: int = 1
    state_overrides: Dict[str, object] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)

    def build_state(self) -> FinancialState:
        payload = FinancialState().model_dump()
        payload.update(self.state_overrides)
        return FinancialState(**payload)


SCENARIOS: List[ScenarioSpec] = [
    ScenarioSpec(
        id="rent_shock",
        title="Rent Shock",
        description="Rent spikes suddenly while income stays flat.",
        focus="Liquidity protection",
        recommended_action=ActionType.SAVE_MONEY,
        state_overrides={
            "balance": 3200.0,
            "monthly_income": 4200.0,
            "expenses": 3900.0,
            "debt": 4800.0,
            "credit_score": 660,
            "investments": 900.0,
            "market_trend": -0.015,
            "emergency_risk": 0.18,
            "has_insurance": False,
        },
        tags=["housing", "cashflow", "stress"],
    ),
    ScenarioSpec(
        id="salary_cut",
        title="Salary Cut",
        description="A reduced paycheck forces the agent to rebalance spending and debt.",
        focus="Debt control",
        recommended_action=ActionType.PAY_DEBT,
        state_overrides={
            "balance": 5400.0,
            "monthly_income": 3200.0,
            "expenses": 2950.0,
            "debt": 7400.0,
            "credit_score": 642,
            "investments": 2600.0,
            "market_trend": 0.002,
            "emergency_risk": 0.12,
            "has_insurance": True,
        },
        tags=["income", "debt", "recovery"],
    ),
    ScenarioSpec(
        id="windfall_choice",
        title="Windfall Choice",
        description="A bonus lands in the account and the agent must decide whether to deploy it or protect it.",
        focus="Capital allocation",
        recommended_action=ActionType.INVEST_STOCK,
        state_overrides={
            "balance": 9800.0,
            "monthly_income": 5200.0,
            "expenses": 2700.0,
            "debt": 2200.0,
            "credit_score": 718,
            "investments": 1400.0,
            "market_trend": 0.045,
            "emergency_risk": 0.05,
            "has_insurance": True,
        },
        tags=["bonus", "growth", "allocation"],
    ),
    ScenarioSpec(
        id="medical_bill",
        title="Medical Bill",
        description="Unexpected medical costs create pressure on cash and credit.",
        focus="Risk hedging",
        recommended_action=ActionType.BUY_INSURANCE,
        state_overrides={
            "balance": 2100.0,
            "monthly_income": 4600.0,
            "expenses": 3150.0,
            "debt": 9700.0,
            "credit_score": 608,
            "investments": 700.0,
            "market_trend": -0.01,
            "emergency_risk": 0.29,
            "has_insurance": False,
        },
        tags=["health", "insurance", "emergency"],
    ),
    ScenarioSpec(
        id="market_whiplash",
        title="Market Whiplash",
        description="Investments are volatile and the agent must decide whether to keep buying risk or pause.",
        focus="Volatility management",
        recommended_action=ActionType.SAVE_MONEY,
        state_overrides={
            "balance": 6500.0,
            "monthly_income": 4700.0,
            "expenses": 2600.0,
            "debt": 3000.0,
            "credit_score": 702,
            "investments": 5600.0,
            "market_trend": -0.06,
            "emergency_risk": 0.09,
            "has_insurance": True,
        },
        tags=["markets", "volatility", "capital"],
    ),
    ScenarioSpec(
        id="debt_refinance",
        title="Debt Refinance",
        description="The agent has enough liquidity to trim expensive debt without getting overconfident.",
        focus="Balance-sheet repair",
        recommended_action=ActionType.PAY_DEBT,
        state_overrides={
            "balance": 7800.0,
            "monthly_income": 4400.0,
            "expenses": 2850.0,
            "debt": 11200.0,
            "credit_score": 635,
            "investments": 1300.0,
            "market_trend": 0.01,
            "emergency_risk": 0.14,
            "has_insurance": True,
        },
        tags=["debt", "refinance", "cashflow"],
    ),
]


def get_scenario(scenario_id: str) -> ScenarioSpec:
    for scenario in SCENARIOS:
        if scenario.id == scenario_id:
            return scenario
    raise KeyError(f"Unknown scenario: {scenario_id}")
