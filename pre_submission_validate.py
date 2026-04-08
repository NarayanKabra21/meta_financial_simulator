from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

import yaml

ROOT = Path(__file__).resolve().parent


class ValidationError(RuntimeError):
    pass


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        text=True,
        capture_output=True,
        timeout=None if timeout == 0 else timeout,
        check=False,
    )


def _assert_env_vars() -> None:
    required = ["API_BASE_URL", "MODEL_NAME", "HF_TOKEN"]
    missing = [name for name in required if not os.environ.get(name, "").strip()]
    if missing:
        raise ValidationError(f"Missing required env vars: {', '.join(missing)}")


def _assert_openenv_yaml() -> None:
    path = ROOT / "openenv.yaml"
    if not path.exists():
        raise ValidationError("openenv.yaml not found")

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValidationError("openenv.yaml must parse to a mapping")

    api = data.get("api", {})
    if api.get("reset") != "/reset" or api.get("step") != "/step" or api.get("state") != "/state":
        raise ValidationError("openenv.yaml api routes must include /reset, /step, /state")

    schema = (((data.get("observation_space") or {}).get("schema")) or {})
    required_fields = [
        "balance",
        "monthly_income",
        "expenses",
        "debt",
        "credit_score",
        "investments",
        "market_trend",
        "emergency_risk",
        "month",
        "history",
    ]
    missing = [field for field in required_fields if field not in schema]
    if missing:
        raise ValidationError(f"openenv observation schema missing fields: {missing}")

    tasks = data.get("tasks", [])
    if not isinstance(tasks, list) or len(tasks) < 3:
        raise ValidationError("openenv.yaml must define at least 3 graded tasks")


def _assert_python_contract_files() -> None:
    models_path = ROOT / "backend" / "app" / "env" / "models.py"
    env_path = ROOT / "backend" / "app" / "env" / "financial_env.py"
    routes_path = ROOT / "backend" / "app" / "api" / "routes.py"

    if not all(path.exists() for path in [models_path, env_path, routes_path]):
        raise ValidationError("One or more required backend files are missing")

    models_text = models_path.read_text(encoding="utf-8")
    for symbol in ["class FinancialState", "class StepResult", "class RunTaskResult"]:
        if symbol not in models_text:
            raise ValidationError(f"Typed model not found in models.py: {symbol}")

    env_text = env_path.read_text(encoding="utf-8")
    for symbol in ["def reset(", "def step(", "def state("]:
        if symbol not in env_text:
            raise ValidationError(f"Environment contract method missing in financial_env.py: {symbol}")

    routes_text = routes_path.read_text(encoding="utf-8")
    for route in ["@router.post(\"/reset\"", "@router.post(\"/step\"", "@router.get(\"/state\""]:
        if route not in routes_text:
            raise ValidationError(f"API endpoint missing in routes.py: {route}")


def _assert_inference_contract() -> None:
    path = ROOT / "inference.py"
    if not path.exists():
        raise ValidationError("inference.py must exist at repository root")

    text = path.read_text(encoding="utf-8")
    required_snippets = [
        "API_BASE_URL",
        "MODEL_NAME",
        "HF_TOKEN",
        "from openai import OpenAI",
        "_log(\n        \"START\"",
        "_log(\n            \"STEP\"",
        "_log(\n        \"END\"",
    ]
    missing = [snippet for snippet in required_snippets if snippet not in text]
    if missing:
        raise ValidationError(f"inference.py missing required markers/content: {missing}")


def _assert_docker_builds() -> None:
    dockerfile = ROOT / "Dockerfile"
    if not dockerfile.exists():
        raise ValidationError("Root Dockerfile is required for automated docker build")

    result = _run(["docker", "build", "-t", "finagent-submit-check:latest", "."])
    if result.returncode != 0:
        raise ValidationError(
            "Docker build failed\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )


def _assert_space_ping() -> None:
    base_url = os.environ.get("SPACE_URL", "").strip() or os.environ.get("API_BASE_URL", "").strip()
    if not base_url:
        raise ValidationError("SPACE_URL or API_BASE_URL must be set for ping checks")

    root_req = Request(base_url, method="GET")
    try:
        with urlopen(root_req, timeout=20) as resp:
            if resp.status != 200:
                raise ValidationError(f"Space root returned status {resp.status}, expected 200")
    except (HTTPError, URLError) as exc:
        raise ValidationError(f"Space root ping failed: {exc}") from exc

    reset_url = urljoin(base_url.rstrip("/") + "/", "reset")
    reset_req = Request(reset_url, method="POST")
    try:
        with urlopen(reset_req, timeout=20) as resp:
            if resp.status != 200:
                raise ValidationError(f"reset() endpoint returned status {resp.status}, expected 200")
            body = resp.read().decode("utf-8", errors="ignore")
            json.loads(body)
    except (HTTPError, URLError, json.JSONDecodeError) as exc:
        raise ValidationError(f"reset() endpoint validation failed: {exc}") from exc


def _assert_baseline_and_graders() -> None:
    env = os.environ.copy()
    backend_dir = ROOT / "backend"

    baseline = _run([sys.executable, "tests/baseline_inference.py"], cwd=backend_dir, timeout=1200)
    if baseline.returncode != 0:
        raise ValidationError(
            "baseline_inference.py failed\n"
            f"stdout:\n{baseline.stdout}\n"
            f"stderr:\n{baseline.stderr}"
        )

    inference_started = time.perf_counter()
    inference = _run([sys.executable, "inference.py"], cwd=ROOT, timeout=1200)
    inference_elapsed = time.perf_counter() - inference_started
    if inference.returncode != 0:
        raise ValidationError(
            "inference.py failed\n"
            f"stdout:\n{inference.stdout}\n"
            f"stderr:\n{inference.stderr}"
        )
    if inference_elapsed >= 1200:
        raise ValidationError(f"inference.py exceeded runtime budget: {inference_elapsed:.2f}s")

    for difficulty in ["easy", "medium", "hard"]:
        eval_cmd = [
            sys.executable,
            "-c",
            (
                "import os,sys; "
                "sys.path.insert(0, 'backend'); "
                "from app.env.financial_env import FinancialLifeEnv, EnvironmentConfig; "
                "from app.tasks.easy import run_easy_task; "
                "from app.tasks.medium import run_medium_task; "
                "from app.tasks.hard import run_hard_task; "
                "env=FinancialLifeEnv(EnvironmentConfig(horizon_months=36, seed=7)); "
                f"fn={{'easy':run_easy_task,'medium':run_medium_task,'hard':run_hard_task}}['{difficulty}']; "
                "res=fn(env); "
                "print(res.score)"
            ),
        ]
        result = _run(eval_cmd, cwd=ROOT, timeout=1200)
        if result.returncode != 0:
            raise ValidationError(f"{difficulty} grader failed: {result.stderr}")
        try:
            score = float(result.stdout.strip().splitlines()[-1])
        except Exception as exc:
            raise ValidationError(f"Unable to parse {difficulty} score from output: {result.stdout}") from exc
        if not (0.0 <= score <= 1.0):
            raise ValidationError(f"{difficulty} score out of range [0.0,1.0]: {score}")


def main() -> None:
    checks: list[tuple[str, Any]] = [
        ("env_vars", _assert_env_vars),
        ("openenv_yaml", _assert_openenv_yaml),
        ("python_contract", _assert_python_contract_files),
        ("inference_contract", _assert_inference_contract),
        ("hf_space_ping", _assert_space_ping),
        ("docker_build", _assert_docker_builds),
        ("baseline_and_graders", _assert_baseline_and_graders),
    ]

    started = time.perf_counter()
    print("Pre-submission validation started")
    for name, fn in checks:
        step_started = time.perf_counter()
        print(f"- Running check: {name}")
        fn()
        elapsed = time.perf_counter() - step_started
        print(f"  OK: {name} ({elapsed:.2f}s)")

    total = time.perf_counter() - started
    print(f"All checks passed in {total:.2f}s")


if __name__ == "__main__":
    try:
        main()
    except ValidationError as exc:
        print(f"Validation failed: {exc}")
        sys.exit(1)
