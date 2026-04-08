from __future__ import annotations

from enum import Enum
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    SAVE_MONEY = "save_money"
    INVEST_STOCK = "invest_stock"
    PAY_DEBT = "pay_debt"
    TAKE_LOAN = "take_loan"
    SPEND_LUXURY = "spend_luxury"
    BUY_INSURANCE = "buy_insurance"


class FinancialEvent(BaseModel):
    month: int
    event_type: Literal["medical_emergency", "job_loss", "market_crash", "none"]
    impact: float
    note: str


class TransactionBreakdown(BaseModel):
    starting_balance: float = 0.0
    ending_balance: float = 0.0
    starting_debt: float = 0.0
    ending_debt: float = 0.0
    starting_investments: float = 0.0
    ending_investments: float = 0.0
    income_added: float = 0.0
    expenses_paid: float = 0.0
    debt_interest_charged: float = 0.0
    invested_amount: float = 0.0
    debt_paid: float = 0.0
    loan_cash_received: float = 0.0
    loan_debt_added: float = 0.0
    luxury_spend: float = 0.0
    insurance_premium: float = 0.0
    emergency_cost: float = 0.0
    market_crash_loss: float = 0.0
    investment_return: float = 0.0
    live_market_return: float = 0.0
    live_market_price: float = 0.0
    market_data_source: str = "simulated"
    balance_delta: float = 0.0
    debt_delta: float = 0.0
    investments_delta: float = 0.0
    net_worth_delta: float = 0.0


class ActionRecord(BaseModel):
    month: int
    action: ActionType
    reward: float
    net_worth: float
    balance: float
    investments: float
    debt: float
    credit_score: int
    event: Optional[FinancialEvent] = None
    transaction: Optional[TransactionBreakdown] = None


class FinancialState(BaseModel):
    balance: float = 5000.0
    monthly_income: float = 4500.0
    expenses: float = 3000.0
    debt: float = 6000.0
    credit_score: int = 680
    investments: float = 1500.0
    market_trend: float = 0.02
    emergency_risk: float = 0.1
    month: int = 0
    has_insurance: bool = False
    history: List[ActionRecord] = Field(default_factory=list)

    @property
    def net_worth(self) -> float:
        return self.balance + self.investments - self.debt


class StepResult(BaseModel):
    state: FinancialState
    reward: float
    done: bool
    info: Dict[str, str] = Field(default_factory=dict)
    decision: Optional[AgentDecision] = None
    explanation: Optional["DecisionExplanation"] = None
    transaction: Optional[TransactionBreakdown] = None


class AgentDecision(BaseModel):
    action: ActionType
    reason: str


class DecisionExplanation(BaseModel):
    summary: str
    signals: List[str] = Field(default_factory=list)
    tradeoffs: List[str] = Field(default_factory=list)
    profit_strategy: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    next_best_actions: List[str] = Field(default_factory=list)


class ScenarioRunResult(BaseModel):
    batch_id: str
    scenario_id: str
    scenario_title: str
    scenario_description: str
    streamed_at: str
    decision: AgentDecision
    explanation: DecisionExplanation
    step: StepResult


class AgentGrade(BaseModel):
    overall: float
    alignment: float
    reward_quality: float
    risk_management: float
    explanation_quality: float
    verdict: str


class LiveStreamEvent(BaseModel):
    event_id: str
    timestamp: str
    scenario_id: str
    scenario_title: str
    decision: AgentDecision
    explanation: DecisionExplanation
    grade: AgentGrade
    step: StepResult


class LiveStreamAnalysis(BaseModel):
    events_analyzed: int
    average_grade: float
    average_reward: float
    recommended_alignment_rate: float
    action_distribution: Dict[str, int] = Field(default_factory=dict)
    strongest_signal: str
    top_concern: str


class LiveStreamStatus(BaseModel):
    running: bool
    interval_seconds: float
    total_events: int
    last_event_at: Optional[str] = None
    analysis: LiveStreamAnalysis


class RunTaskResult(BaseModel):
    difficulty: Literal["easy", "medium", "hard"]
    score: float
    summary: str
    final_state: FinancialState
