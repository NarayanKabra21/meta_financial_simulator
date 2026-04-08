from app.env.financial_env import EnvironmentConfig, FinancialLifeEnv
from app.env.models import ActionType


def test_reset_returns_initial_state() -> None:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=12, seed=42))
    state = env.reset()
    assert state.month == 0
    assert state.balance > 0


def test_step_progresses_month() -> None:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=12, seed=42))
    env.reset()
    result = env.step(ActionType.SAVE_MONEY)
    assert result.state.month == 1
    assert isinstance(result.reward, float)


def test_done_after_horizon() -> None:
    env = FinancialLifeEnv(EnvironmentConfig(horizon_months=1, seed=42))
    env.reset()
    result = env.step(ActionType.SAVE_MONEY)
    assert result.done is True
