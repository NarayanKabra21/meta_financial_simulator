from __future__ import annotations

import logging
from typing import List

from app.env.financial_env import FinancialLifeEnv
from app.env.models import ActionType, FinancialState

logger = logging.getLogger(__name__)


class FinancialSimulator:
    def __init__(self, env: FinancialLifeEnv) -> None:
        self.env = env

    def run_with_actions(self, actions: List[ActionType], reset: bool = True) -> FinancialState:
        if reset:
            self.env.reset()

        for action in actions:
            result = self.env.step(action)
            if result.done:
                break

        final_state = self.env.state()
        logger.info("Simulation finished at month=%s net_worth=%.2f", final_state.month, final_state.net_worth)
        return final_state
