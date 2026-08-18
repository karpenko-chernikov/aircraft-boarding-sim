from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
import statistics

from .config import CabinConfig, SimConfig
from .simulation import run_boarding
from .strategies import strategy_names


@dataclass
class StrategyStats:
    strategy: str
    rows: int
    n: int
    mean_s: float
    std_s: float
    median_s: float
    p16_s: float
    p84_s: float


def _one(args: tuple[str, int, int, int, int, int]) -> tuple[str, int, float]:
    strategy, rows, seed, left, right, bag = args
    cabin = CabinConfig(rows=rows, left_seats=left, right_seats=right, baggage_time_s=float(bag))
    result = run_boarding(strategy, cabin=cabin, sim=SimConfig(seed=seed))
    return strategy, rows, result.time_s


def compare_strategies(
    *,
    rows: int = 30,
    runs: int = 40,
    strategies: list[str] | None = None,
    left_seats: int = 3,
    right_seats: int = 3,
    baggage_time_s: float = 12.0,
    workers: int | None = None,
) -> list[StrategyStats]:
    names = strategies or strategy_names()
    jobs = [
        (name, rows, seed, left_seats, right_seats, int(baggage_time_s))
        for name in names
        for seed in range(runs)
    ]
    times: dict[str, list[float]] = {name: [] for name in names}

    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_one, job) for job in jobs]
        for fut in as_completed(futs):
            name, _, t = fut.result()
            times[name].append(t)

    stats: list[StrategyStats] = []
    for name in names:
        xs = sorted(times[name])
        n = len(xs)
        p16 = xs[max(0, int(0.16 * (n - 1)))]
        p84 = xs[min(n - 1, int(0.84 * (n - 1)))]
        stats.append(
            StrategyStats(
                strategy=name,
                rows=rows,
                n=n,
                mean_s=statistics.fmean(xs),
                std_s=statistics.pstdev(xs) if n > 1 else 0.0,
                median_s=statistics.median(xs),
                p16_s=p16,
                p84_s=p84,
            )
        )
    stats.sort(key=lambda s: s.mean_s)
    return stats
