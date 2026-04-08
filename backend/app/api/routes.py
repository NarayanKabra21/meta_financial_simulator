from __future__ import annotations

import io
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.continuous_stream import ContinuousAgentStream
from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv
from app.env.models import LiveStreamAnalysis, LiveStreamEvent, LiveStreamStatus
from app.env.models import ActionType, AgentDecision, FinancialState, RunTaskResult, ScenarioRunResult, StepResult
from app.explainability import explain_decision
from app.kafka_stream import KafkaScenarioStreamer
from app.scenarios import SCENARIOS, ScenarioSpec, get_scenario
from app.tasks.easy import run_easy_task
from app.tasks.hard import run_hard_task
from app.tasks.medium import run_medium_task

router = APIRouter()
env = FinancialLifeEnv(EnvironmentConfig(horizon_months=36))
agent = LlamaFinancialAgent()
leaderboard: list[dict[str, float | str]] = []
scenario_streamer = KafkaScenarioStreamer()
scenario_history: list[dict[str, object]] = []
continuous_stream = ContinuousAgentStream()


class ActionPayload(BaseModel):
    action: ActionType


class ScenarioStreamPayload(BaseModel):
    scenario_ids: Optional[list[str]] = None


class StreamStartPayload(BaseModel):
    interval_seconds: float = 4.0


@router.post("/reset", response_model=FinancialState)
def reset() -> FinancialState:
    return env.reset()


@router.get("/state", response_model=FinancialState)
def state() -> FinancialState:
    return env.state()


@router.post("/step", response_model=StepResult)
def step(payload: ActionPayload) -> StepResult:
    action = validate_action(payload.action)
    current_state = env.state()
    step_result = env.step(action)
    explanation = explain_decision(current_state, action, f"Manual selection: {action.value}")
    step_result.decision = AgentDecision(action=action, reason=f"Manual selection: {action.value}")
    step_result.explanation = explanation
    return step_result


@router.post("/run-agent", response_model=StepResult)
async def run_agent() -> StepResult:
    current_state = env.state()
    decision = await agent.decide(current_state)
    action = validate_action(decision.action)
    step_result = env.step(action)
    explanation = explain_decision(current_state, action, decision.reason)
    step_result.decision = AgentDecision(action=action, reason=decision.reason)
    step_result.explanation = explanation
    return step_result


@router.get("/scenarios")
def list_scenarios() -> list[ScenarioSpec]:
    return SCENARIOS


@router.post("/scenario/{scenario_id}", response_model=ScenarioRunResult)
def run_scenario(scenario_id: str) -> ScenarioRunResult:
    try:
        scenario = get_scenario(scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    result = scenario_streamer.stream([scenario])[0]
    scenario_history.insert(0, result.model_dump())
    del scenario_history[25:]
    return result


@router.post("/scenario-stream", response_model=list[ScenarioRunResult])
def run_scenario_stream(payload: ScenarioStreamPayload) -> list[ScenarioRunResult]:
    scenarios = SCENARIOS
    if payload.scenario_ids:
        selected: list[ScenarioSpec] = []
        for scenario_id in payload.scenario_ids:
            selected.append(get_scenario(scenario_id))
        scenarios = selected

    results = scenario_streamer.stream(scenarios)
    scenario_history[:0] = [result.model_dump() for result in results]
    del scenario_history[25:]
    return results


@router.get("/scenario-stream/history")
def scenario_stream_history() -> list[dict[str, object]]:
    return scenario_history


@router.post("/continuous/start", response_model=LiveStreamStatus)
async def start_continuous_stream(payload: StreamStartPayload) -> LiveStreamStatus:
    return await continuous_stream.start(payload.interval_seconds)


@router.post("/continuous/stop", response_model=LiveStreamStatus)
async def stop_continuous_stream() -> LiveStreamStatus:
    return await continuous_stream.stop()


@router.get("/continuous/status", response_model=LiveStreamStatus)
def continuous_status() -> LiveStreamStatus:
    return continuous_stream.status()


@router.get("/continuous/events", response_model=list[LiveStreamEvent])
def continuous_events(limit: int = 30) -> list[LiveStreamEvent]:
    return continuous_stream.events(limit=limit)


@router.get("/continuous/analysis", response_model=LiveStreamAnalysis)
def continuous_analysis() -> LiveStreamAnalysis:
    return continuous_stream.analysis()


@router.post("/run-task/{difficulty}", response_model=RunTaskResult)
def run_task(difficulty: Literal["easy", "medium", "hard"]) -> RunTaskResult:
    result: RunTaskResult
    if difficulty == "easy":
        result = run_easy_task(env)
    elif difficulty == "medium":
        result = run_medium_task(env)
    elif difficulty == "hard":
        result = run_hard_task(env)
    else:
        raise HTTPException(status_code=400, detail="Invalid difficulty")

    leaderboard.append(
        {
            "difficulty": result.difficulty,
            "score": result.score,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )
    leaderboard.sort(key=lambda item: float(item["score"]), reverse=True)
    del leaderboard[20:]
    return result


@router.get("/leaderboard")
def get_leaderboard() -> list[dict[str, float | str]]:
    return leaderboard


@router.get("/export")
def export_simulation_csv() -> StreamingResponse:
    state_data = env.state()
    output = io.StringIO()
    output.write("month,action,reward,net_worth,debt,credit_score,event\n")
    for row in state_data.history:
        event_name = row.event.event_type if row.event else "none"
        output.write(
            f"{row.month},{row.action.value},{row.reward},{row.net_worth},{row.debt},{row.credit_score},{event_name}\n"
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=finagent_simulation.csv"},
    )
