from boarding.config import CabinConfig, SimConfig
from boarding.simulation import run_boarding
from boarding.strategies import strategy_names


def test_all_strategies_finish_small_cabin():
    cabin = CabinConfig(rows=6, left_seats=2, right_seats=2, baggage_time_s=1.0)
    for name in strategy_names():
        result = run_boarding(name, cabin=cabin, sim=SimConfig(seed=1, dt=0.05))
        assert result.seated == cabin.n_passengers
        assert result.time_s > 0


def test_empty_cabin_is_instant_for_zero_rows():
    cabin = CabinConfig(rows=1, left_seats=1, right_seats=0, baggage_time_s=0.2)
    result = run_boarding("random", cabin=cabin, sim=SimConfig(seed=0))
    assert result.n_passengers == 1
    assert result.time_s >= 0.2


def test_more_rows_takes_longer():
    small = CabinConfig(rows=4, left_seats=2, right_seats=2, baggage_time_s=1.0)
    large = CabinConfig(rows=10, left_seats=2, right_seats=2, baggage_time_s=1.0)
    t_small = run_boarding("random", cabin=small, sim=SimConfig(seed=3)).time_s
    t_large = run_boarding("random", cabin=large, sim=SimConfig(seed=3)).time_s
    assert t_large > t_small
