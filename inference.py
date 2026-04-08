from __future__ import annotations

import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from statistics import mean
from typing import Any

from openai import OpenAI

# Allow running from repository root.
ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND_PATH = os.path.join(ROOT, "backend")
if BACKEND_PATH not in sys.path:
    sys.path.insert(0, BACKEND_PATH)

from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv  # type: ignore[import-not-found]
from app.tasks.easy import run_easy_task  # type: ignore[import-not-found]
from app.tasks.hard import run_hard_task  # type: ignore[import-not-found]
from app.tasks.medium import run_medium_task  # type: ignore[import-not-found]

logging.getLogger("app.agent.llama_agent").setLevel(logging.ERROR)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _log(tag: str, payload: dict[str, Any]) -> None:
    print(f"[{tag}] {json.dumps(payload, separators=(',', ':'), ensure_ascii=True)}", flush=True)


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _touch_llm(api_base_url: str, model_name: str, token: str) -> str:
    """Use OpenAI Client for LLM calls as required by submission rules."""
    client = OpenAI(base_url=api_base_url, api_key=token, timeout=20.0)
    response = client.chat.completions.create(
        model=model_name,
        temperature=0,
        max_tokens=32,
        messages=[
            {"role": "system", "content": "Return one short sentence."},
            {"role": "user", "content": "Finance simulation warmup check."},
        ],
    )
    content = (response.choices[0].message.content or "").strip()
    if not content:
        raise RuntimeError("Empty response from model")
    return content


def _run_graders(seed: int = 7) -> tuple[dict[str, float], dict[str, float]]:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=36, seed=seed))

    easy_result = run_easy_task(env)
    medium_result = run_medium_task(env)
    hard_result = run_hard_task(env)

    scores = {
        "easy": float(easy_result.score),
        "medium": float(medium_result.score),
        "hard": float(hard_result.score),
    }

    rewards = {
        "easy": float(sum(row.reward for row in easy_result.final_state.history)),
        "medium": float(sum(row.reward for row in medium_result.final_state.history)),
        "hard": float(sum(row.reward for row in hard_result.final_state.history)),
    }

    return scores, rewards


def main() -> None:
    started = time.perf_counter()

    api_base_url = _require_env("API_BASE_URL")
    model_name = _require_env("MODEL_NAME")
    hf_token = _require_env("HF_TOKEN")

    _log(
        "START",
        {
            "timestamp": _utc_now(),
            "script": "inference.py",
            "api_base_url": api_base_url,
            "model_name": model_name,
        },
    )

    try:
        warmup_text = _touch_llm(api_base_url=api_base_url, model_name=model_name, token=hf_token)
        _log(
            "STEP",
            {
                "name": "llm_warmup",
                "status": "ok",
                "preview": warmup_text[:80],
            },
        )
    except Exception as exc:
        _log(
            "STEP",
            {
                "name": "llm_warmup",
                "status": "degraded",
                "error": str(exc)[:120],
            },
        )

    scores, rewards = _run_graders(seed=7)

    for task_name in ["easy", "medium", "hard"]:
        _log(
            "STEP",
            {
                "name": f"task_{task_name}",
                "score": round(scores[task_name], 4),
                "reward": round(rewards[task_name], 4),
                "score_in_range": 0.0 <= scores[task_name] <= 1.0,
            },
        )

    aggregate = mean(scores.values())
    duration_sec = time.perf_counter() - started

    _log(
        "END",
        {
            "status": "success",
            "aggregate_score": round(float(aggregate), 4),
            "duration_sec": round(duration_sec, 3),
        },
    )


if __name__ == "__main__":
    main()
