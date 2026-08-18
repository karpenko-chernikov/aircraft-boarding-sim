"""Agent-based aircraft boarding simulator."""

from .config import CabinConfig, SimConfig
from .simulation import BoardingResult, run_boarding
from .strategies import STRATEGIES, strategy_names

__all__ = [
    "CabinConfig",
    "SimConfig",
    "BoardingResult",
    "run_boarding",
    "STRATEGIES",
    "strategy_names",
]
