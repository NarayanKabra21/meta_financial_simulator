from __future__ import annotations

import json
import os
import logging
from datetime import datetime
from typing import List
from uuid import uuid4

from app.agent.llama_agent import LlamaFinancialAgent, validate_action
from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv
from app.env.models import AgentDecision, ScenarioRunResult, StepResult
from app.explainability import explain_decision
from app.scenarios import ScenarioSpec

logger = logging.getLogger(__name__)

try:
    from kafka import KafkaConsumer, KafkaProducer  # type: ignore
except Exception:  # pragma: no cover - optional dependency fallback
    KafkaConsumer = None
    KafkaProducer = None


class KafkaScenarioStreamer:
    def __init__(self, bootstrap_servers: str | None = None, topic: str = "finagent.scenarios") -> None:
        self.bootstrap_servers = bootstrap_servers or os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.topic = topic
        self.agent = LlamaFinancialAgent()

    def _build_env(self) -> FinancialLifeEnv:
        return FinancialLifeEnv(EnvironmentConfig(horizon_months=36))

    async def _simulate(self, scenario: ScenarioSpec, batch_id: str) -> ScenarioRunResult:
        env = self._build_env()
        env.reset()
        env.config.horizon_months = scenario.horizon_months
        env.load_state(scenario.build_state())
        current_state = env.state()
        decision = await self.agent.decide(current_state)
        action = validate_action(decision.action)
        step_result = env.step(action)
        explanation = explain_decision(current_state, action, decision.reason, scenario)
        step_result.decision = AgentDecision(action=action, reason=decision.reason)
        step_result.explanation = explanation
        return ScenarioRunResult(
            batch_id=batch_id,
            scenario_id=scenario.id,
            scenario_title=scenario.title,
            scenario_description=scenario.description,
            streamed_at=datetime.utcnow().isoformat(),
            decision=AgentDecision(action=action, reason=decision.reason),
            explanation=explanation,
            step=step_result,
        )

    def stream(self, scenarios: List[ScenarioSpec]) -> List[ScenarioRunResult]:
        batch_id = uuid4().hex

        if KafkaProducer is None or KafkaConsumer is None:
            logger.warning("Kafka client unavailable, falling back to direct scenario simulation")
            import asyncio

            return asyncio.run(self._stream_without_kafka(scenarios, batch_id))

        producer = KafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        )
        consumer = KafkaConsumer(
            self.topic,
            bootstrap_servers=self.bootstrap_servers,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
            auto_offset_reset="latest",
            enable_auto_commit=False,
            consumer_timeout_ms=1000,
            group_id=f"finagent-{batch_id}",
        )

        try:
            consumer.poll(timeout_ms=100)
            for scenario in scenarios:
                producer.send(
                    self.topic,
                    {
                        "batch_id": batch_id,
                        "scenario": scenario.model_dump(),
                    },
                )
            producer.flush()

            results: List[ScenarioRunResult] = []
            while len(results) < len(scenarios):
                message_pack = consumer.poll(timeout_ms=1000)
                if not message_pack:
                    break
                for records in message_pack.values():
                    for record in records:
                        payload = record.value
                        if payload.get("batch_id") != batch_id:
                            continue
                        scenario = ScenarioSpec(**payload["scenario"])
                        import asyncio

                        results.append(asyncio.run(self._simulate(scenario, batch_id)))
            return results
        finally:
            consumer.close()
            producer.close()

    async def _stream_without_kafka(self, scenarios: List[ScenarioSpec], batch_id: str) -> List[ScenarioRunResult]:
        results: List[ScenarioRunResult] = []
        for scenario in scenarios:
            results.append(await self._simulate(scenario, batch_id))
        return results
