export type ActionType =
  | "save_money"
  | "invest_stock"
  | "pay_debt"
  | "take_loan"
  | "spend_luxury"
  | "buy_insurance";

export type AgentDecision = {
  action: ActionType;
  reason: string;
};

export type DecisionExplanation = {
  summary: string;
  signals: string[];
  tradeoffs: string[];
  profit_strategy: string[];
  confidence: number;
  next_best_actions: string[];
};

export type TransactionBreakdown = {
  starting_balance: number;
  ending_balance: number;
  starting_debt: number;
  ending_debt: number;
  starting_investments: number;
  ending_investments: number;
  income_added: number;
  expenses_paid: number;
  debt_interest_charged: number;
  invested_amount: number;
  debt_paid: number;
  loan_cash_received: number;
  loan_debt_added: number;
  luxury_spend: number;
  insurance_premium: number;
  emergency_cost: number;
  market_crash_loss: number;
  investment_return: number;
  balance_delta: number;
  debt_delta: number;
  investments_delta: number;
  net_worth_delta: number;
};

export type FinancialEvent = {
  month: number;
  event_type: "medical_emergency" | "job_loss" | "market_crash" | "none";
  impact: number;
  note: string;
};

export type ActionRecord = {
  month: number;
  action: ActionType;
  reward: number;
  net_worth: number;
  debt: number;
  credit_score: number;
  event?: FinancialEvent;
  transaction?: TransactionBreakdown;
  balance: number;
  investments: number;
};

export type ScenarioSpec = {
  id: string;
  title: string;
  description: string;
  focus: string;
  recommended_action: ActionType;
  horizon_months: number;
  state_overrides: Record<string, unknown>;
  tags: string[];
};

export type FinancialState = {
  balance: number;
  monthly_income: number;
  expenses: number;
  debt: number;
  credit_score: number;
  investments: number;
  market_trend: number;
  emergency_risk: number;
  month: number;
  has_insurance: boolean;
  history: ActionRecord[];
};

export type StepResult = {
  state: FinancialState;
  reward: number;
  done: boolean;
  info: Record<string, string>;
  decision?: AgentDecision | null;
  explanation?: DecisionExplanation | null;
  transaction?: TransactionBreakdown | null;
};

export type ScenarioRunResult = {
  batch_id: string;
  scenario_id: string;
  scenario_title: string;
  scenario_description: string;
  streamed_at: string;
  decision: AgentDecision;
  explanation: DecisionExplanation;
  step: StepResult;
};

export type AgentGrade = {
  overall: number;
  alignment: number;
  reward_quality: number;
  risk_management: number;
  explanation_quality: number;
  verdict: string;
};

export type LiveStreamEvent = {
  event_id: string;
  timestamp: string;
  scenario_id: string;
  scenario_title: string;
  decision: AgentDecision;
  explanation: DecisionExplanation;
  grade: AgentGrade;
  step: StepResult;
};

export type LiveStreamAnalysis = {
  events_analyzed: number;
  average_grade: number;
  average_reward: number;
  recommended_alignment_rate: number;
  action_distribution: Record<string, number>;
  strongest_signal: string;
  top_concern: string;
};

export type LiveStreamStatus = {
  running: boolean;
  interval_seconds: number;
  total_events: number;
  last_event_at?: string | null;
  analysis: LiveStreamAnalysis;
};

export type TaskResult = {
  difficulty: "easy" | "medium" | "hard";
  score: number;
  summary: string;
  final_state: FinancialState;
};
