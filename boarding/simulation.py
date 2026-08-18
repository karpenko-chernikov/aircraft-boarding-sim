from __future__ import annotations

from dataclasses import dataclass
import random

from .config import CabinConfig, SimConfig
from .passenger import Passenger
from .strategies import STRATEGIES


@dataclass
class BoardingResult:
    time_s: float
    n_passengers: int
    strategy: str
    rows: int
    seed: int
    seated: int


def empty_seats(cabin: CabinConfig) -> dict[str, list[list[Passenger | None]]]:
    return {
        "L": [[None] * cabin.left_seats for _ in range(cabin.rows)],
        "R": [[None] * cabin.right_seats for _ in range(cabin.rows)],
    }


def run_boarding(
    strategy: str,
    cabin: CabinConfig | None = None,
    sim: SimConfig | None = None,
) -> BoardingResult:
    cabin = cabin or CabinConfig()
    sim = sim or SimConfig()
    if strategy not in STRATEGIES:
        known = ", ".join(STRATEGIES)
        raise KeyError(f"Unknown strategy {strategy!r}. Choose from: {known}")

    rng = random.Random(sim.seed)
    people = STRATEGIES[strategy](cabin, rng)
    seats = empty_seats(cabin)

    t = 0.0
    while t < sim.max_time_s:
        for p in people:
            p.update(sim.dt, cabin, people, seats)
        t += sim.dt
        if all(p.state == "seated" for p in people):
            return BoardingResult(
                time_s=t,
                n_passengers=len(people),
                strategy=strategy,
                rows=cabin.rows,
                seed=sim.seed,
                seated=len(people),
            )

    seated = sum(p.state == "seated" for p in people)
    raise RuntimeError(
        f"Boarding did not finish in {sim.max_time_s:.0f}s "
        f"({seated}/{len(people)} seated, strategy={strategy})"
    )
