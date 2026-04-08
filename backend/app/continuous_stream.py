from __future__ import annotations

import asyncio
import contextlib
import random
from collections import deque
from datetime import datetime
from uuid import uuid4

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv
from app.env.models import AgentDecision, AgentGrade, LiveStreamAnalysis, LiveStreamEvent, LiveStreamStatus
from app.explainability import explain_decision
from app.scenarios import SCENARIOS, ScenarioSpec


class ContinuousAgentStream:
    def __init__(self, max_history: int = 240) -> None:
        self.agent = LlamaFinancialAgent()
        self._history: deque[LiveStreamEvent] = deque(maxlen=max_history)
        self._task: asyncio.Task[None] | None = None
        self._running = False
        self._interval_seconds = 4.0
        self._random = random.Random()

    def _mutate_scenario_state(self, scenario: ScenarioSpec):
        state = scenario.build_state()
        state.balance = max(300.0, state.balance * self._random.uniform(0.7, 1.25))
        state.monthly_income = max(1200.0, state.monthly_income * self._random.uniform(0.8, 1.2))
        state.expenses = max(900.0, state.expenses * self._random.uniform(0.85, 1.35))
        state.debt = max(0.0, state.debt * self._random.uniform(0.7, 1.35))
        state.market_trend = max(-0.09, min(0.09, state.market_trend + self._random.uniform(-0.03, 0.03)))
        state.emergency_risk = max(0.02, min(0.6, state.emergency_risk + self._random.uniform(-0.06, 0.1)))
        return state

    def _score_reward(self, reward: float) -> float:
        normalized = 0.5 + (reward / 3.0)
        return max(0.0, min(1.0, normalized))

    def _score_risk_management(self, decision_action: str, emergency_risk: float, has_insurance: bool, debt: float, balance: float) -> float:
        score = 0.45
        if emergency_risk > 0.22 and decision_action == "buy_insurance":
            score += 0.3
        if debt > balance * 1.2 and decision_action == "pay_debt":
            score += 0.2
        if decision_action == "save_money":
            score += 0.1
        if decision_action == "spend_luxury" and emergency_risk > 0.2:
            score -= 0.2
        if has_insurance and decision_action == "buy_insurance":
            score -= 0.08
        return max(0.0, min(1.0, score))

    def _score_explanation_quality(self, reason: str, signals: list[str], tradeoffs: list[str]) -> float:
        reason_score = 1.0 if len(reason.strip()) >= 24 else 0.65
        structure_score = min(1.0, (len(signals) + len(tradeoffs)) / 5.0)
        return round(max(0.0, min(1.0, 0.55 * reason_score + 0.45 * structure_score)), 3)

    def _grade(self, scenario: ScenarioSpec, decision: AgentDecision, reward: float, explanation) -> AgentGrade:
        alignment = 1.0 if decision.action == scenario.recommended_action else 0.45
        reward_quality = self._score_reward(reward)
        risk_management = self._score_risk_management(
            decision.action.value,
            scenario.state_overrides.get("emergency_risk", 0.1),
            bool(scenario.state_overrides.get("has_insurance", False)),
            float(scenario.state_overrides.get("debt", 0.0)),
            float(scenario.state_overrides.get("balance", 1.0)),
        )
        explanation_quality = self._score_explanation_quality(decision.reason, explanation.signals, explanation.tradeoffs)

        overall = round(
            0.35 * alignment + 0.25 * reward_quality + 0.25 * risk_management + 0.15 * explanation_quality,
            3,
        )
        verdict = "excellent" if overall >= 0.82 else "good" if overall >= 0.65 else "watch"
        return AgentGrade(
            overall=overall,
            alignment=round(alignment, 3),
            reward_quality=round(reward_quality, 3),
            risk_management=round(risk_management, 3),
            explanation_quality=round(explanation_quality, 3),
            verdict=verdict,
        )

    async def _generate_event(self) -> LiveStreamEvent:
        scenario = self._random.choice(SCENARIOS)
        state = self._mutate_scenario_state(scenario)

        env = FinancialLifeEnv(EnvironmentConfig(horizon_months=1))
        env.reset()
        env.load_state(state)

        current_state = env.state()
        decision = await self.agent.decide(current_state)
        action = validate_action(decision.action)
        step_result = env.step(action)
        explanation = explain_decision(current_state, action, decision.reason, scenario)
        step_result.decision = AgentDecision(action=action, reason=decision.reason)
        step_result.explanation = explanation
        grade = self._grade(scenario, decision, step_result.reward, explanation)

        return LiveStreamEvent(
            event_id=uuid4().hex,
            timestamp=datetime.utcnow().isoformat(),
            scenario_id=scenario.id,
            scenario_title=scenario.title,
            decision=AgentDecision(action=action, reason=decision.reason),
            explanation=explanation,
            grade=grade,
            step=step_result,
        )

    async def _run_loop(self) -> None:
        while self._running:
            event = await self._generate_event()
            self._history.appendleft(event)
            await asyncio.sleep(self._interval_seconds)

    def analysis(self, limit: int = 80) -> LiveStreamAnalysis:
        events = list(self._history)[:limit]
        if not events:
            return LiveStreamAnalysis(
                events_analyzed=0,
                average_grade=0.0,
                average_reward=0.0,
                recommended_alignment_rate=0.0,
                action_distribution={},
                strongest_signal="No live events yet.",
                top_concern="No concerns detected yet.",
            )

        action_distribution: dict[str, int] = {}
        signal_counts: dict[str, int] = {}
        concern_counts: dict[str, int] = {}
        aligned = 0
        total_grade = 0.0
        total_reward = 0.0

        for event in events:
            action_key = event.decision.action.value
            action_distribution[action_key] = action_distribution.get(action_key, 0) + 1
            total_grade += event.grade.overall
            total_reward += event.step.reward
            if event.grade.alignment >= 1.0:
                aligned += 1
            for signal in event.explanation.signals:
                signal_counts[signal] = signal_counts.get(signal, 0) + 1
            for tradeoff in event.explanation.tradeoffs:
                concern_counts[tradeoff] = concern_counts.get(tradeoff, 0) + 1

        strongest_signal = max(signal_counts, key=signal_counts.get) if signal_counts else "Signals are currently mixed."
        top_concern = max(concern_counts, key=concern_counts.get) if concern_counts else "No dominant concern yet."

        return LiveStreamAnalysis(
            events_analyzed=len(events),
            average_grade=round(total_grade / len(events), 3),
            average_reward=round(total_reward / len(events), 3),
            recommended_alignment_rate=round(aligned / len(events), 3),
            action_distribution=action_distribution,
            strongest_signal=strongest_signal,
            top_concern=top_concern,
        )

    async def start(self, interval_seconds: float = 4.0) -> LiveStreamStatus:
        self._interval_seconds = max(0.8, interval_seconds)
        if self._running:
            return self.status()

        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        return self.status()

    async def stop(self) -> LiveStreamStatus:
        self._running = False
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        self._task = None
        return self.status()

    def status(self) -> LiveStreamStatus:
        last_event = self._history[0].timestamp if self._history else None
        return LiveStreamStatus(
            running=self._running,
            interval_seconds=self._interval_seconds,
            total_events=len(self._history),
            last_event_at=last_event,
            analysis=self.analysis(),
        )

    def events(self, limit: int = 30) -> list[LiveStreamEvent]:
        return list(self._history)[: max(1, min(limit, 120))]
