# FinAgent OpenEnv - AI Financial Life Simulator

## Problem Statement
FinAgent OpenEnv simulates real-world personal finance over time and exposes an OpenEnv-compatible API that lets an AI agent (Ollama Llama3) make monthly financial decisions.

The environment is designed to optimize:
- Net worth growth
- Financial stability and resilience
- Debt and risk minimization

## Architecture (Text Diagram)

```text
+-----------------------+          +--------------------------+
| React Dashboard       |  HTTP    | FastAPI Backend          |
| - Charts (Recharts)   +--------->+ - OpenEnv API            |
| - Simulation controls |          | - Task graders           |
| - Logs panel          |          | - Agent runner           |
+-----------+-----------+          +-----------+--------------+
            |                                  |
            |                                  | State/Action loop
            |                                  v
            |                      +----------------------------+
            |                      | FinancialLifeEnv           |
            |                      | - reset(), step(), state() |
            |                      | - reward shaping           |
            |                      | - random market/life events|
            |                      +-----------+----------------+
            |                                  |
            |                                  | prompt + state
            |                                  v
            |                      +----------------------------+
            +--------------------->| Ollama llama3 (local)     |
                                   | Action reasoning           |
                                   +----------------------------+
```

## Project Structure

```text
backend/
  app/
    main.py
    env/
      financial_env.py
      models.py
      reward.py
      simulator.py
    agent/
      llama_agent.py
      prompt_builder.py
      action_parser.py
    tasks/
      easy.py
      medium.py
      hard.py
    api/
      routes.py
  tests/
  requirements.txt

frontend/
  src/
    components/
    pages/
    hooks/
    services/api.ts
  index.html

infra/
  Dockerfile
  backend.Dockerfile
  frontend.Dockerfile
  docker-compose.yml

openenv.yaml
README.md
```

## Features
- OpenEnv-compatible environment with `reset()`, `step(action)`, `state()`
- Dense reward with partial rewards and sequence penalties
- Monthly simulation loop with random events:
  - medical emergency
  - job loss
  - market crash
- AI agent pipeline: State -> Prompt Builder -> LLM -> Action Parser -> Env
- Difficulty tasks and graders: EASY / MEDIUM / HARD (score 0.0 to 1.0)
- FastAPI endpoints for interactive and autonomous simulation
- Fintech-style animated frontend dashboard
- Dockerized backend/frontend/Ollama stack
- GitHub Actions CI: tests, evaluation, docker builds
- Hugging Face Spaces Docker-ready image (`infra/Dockerfile`)

## OpenEnv Compliance
- Real-world domain: household financial planning under stochastic economic shocks
- Typed models: Pydantic models in `backend/app/env/models.py`
- Environment contract: `reset()`, `step(action)`, `state()` in `backend/app/env/financial_env.py`
- OpenEnv manifest: `openenv.yaml` with API, action/observation spaces, reward signals, and graders
- Graded tasks: EASY, MEDIUM, HARD with score range `[0.0, 1.0]`
- Reproducible baseline inference: `python tests/baseline_inference.py` (fixed seeds)
- Spaces deployment artifact: `infra/Dockerfile` (serves on port `7860`)

## Action and Observation Spaces
- Action space (discrete):
  - `save_money`
  - `invest_stock`
  - `pay_debt`
  - `take_loan`
  - `spend_luxury`
  - `buy_insurance`
- Observation space (typed object):
  - `balance`, `monthly_income`, `expenses`
  - `debt`, `credit_score`
  - `investments`, `market_trend`, `emergency_risk`
  - `month`, `history`

## Task Graders
- `easy`: agent-driven solvency and resilience over 12 months
- `medium`: agent-driven growth + debt/risk balancing over 24 months
- `hard`: agent-driven shock handling + long-horizon stability over 36 months
- Every grader returns a score in `[0.0, 1.0]` with partial progress weighting (not binary pass/fail)

## Backend Setup

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173 and proxies API calls via /api to backend.
In local Vite dev mode, /api is proxied to http://localhost:8000.

## API Usage

```bash
# Reset environment
curl -X POST http://localhost:8000/reset

# Get current state
curl http://localhost:8000/state

# Step with action
curl -X POST http://localhost:8000/step \
  -H "Content-Type: application/json" \
  -d '{"action":"pay_debt"}'

# Ask Llama agent to decide + execute one step
curl -X POST http://localhost:8000/run-agent

# Run grader task
curl -X POST http://localhost:8000/run-task/hard
```

## Docker Compose

```bash
docker compose up --build
```

Services:
- backend: `http://localhost:8000`
- frontend: `http://localhost:5173`
- ollama: `http://localhost:11434`

Pull model once:

```bash
docker exec -it finagent-ollama ollama pull llama3
```

## Hugging Face Spaces Deployment (Docker)
1. Create a new Space with Docker SDK.
2. Set repo to this project.
3. Configure Space Dockerfile to use `infra/Dockerfile` (or copy it to root Dockerfile).
4. Expose port `7860`.
5. Optional: mount Ollama endpoint if remote model proxy is used.

## Screenshots Placeholders
- `docs/screenshots/dashboard.png`
- `docs/screenshots/simulation-panel.png`
- `docs/screenshots/logs-panel.png`

## Testing and Evaluation

```bash
cd backend
pytest -q
python tests/evaluate.py
python tests/baseline_inference.py
```

`baseline_inference.py` reports deterministic aggregate scores from fixed seeds.

## Submission Validation

Required environment variables:
- API_BASE_URL
- MODEL_NAME
- HF_TOKEN

Run from repository root:

```bash
python inference.py
python pre_submission_validate.py
```

`inference.py` emits structured logs with `[START]`, `[STEP]`, and `[END]` markers and returns grader scores for easy/medium/hard tasks.

## Future Improvements
- Long-term memory and persona conditioning for agent strategy
- Multi-agent tournaments and leaderboard service
- Scenario editor for custom economic stress tests
- CSV/PDF export and experiment tracking integration
