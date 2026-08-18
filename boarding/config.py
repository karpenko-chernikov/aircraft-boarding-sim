from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CabinConfig:
    """Narrow-body cabin: `left_seats` | aisle | `right_seats`, `rows` deep.

    Distances are in *seat pitches* so the integrator is dimensionless.
    Physical speeds (m/s) are converted with `pitch_m`.
    """

    rows: int = 30
    left_seats: int = 3
    right_seats: int = 3
    pitch_m: float = 0.80
    aisle_speed_mps: float = 0.90
    row_speed_mps: float = 0.30
    min_aisle_gap_m: float = 0.50
    baggage_time_s: float = 12.0

    @property
    def aisle_speed(self) -> float:
        return self.aisle_speed_mps / self.pitch_m

    @property
    def row_speed(self) -> float:
        return self.row_speed_mps / self.pitch_m

    @property
    def min_aisle_gap(self) -> float:
        return self.min_aisle_gap_m / self.pitch_m

    @property
    def n_passengers(self) -> int:
        return self.rows * (self.left_seats + self.right_seats)

    def seats_on(self, side: str) -> int:
        return self.left_seats if side == "L" else self.right_seats


@dataclass(frozen=True)
class SimConfig:
    dt: float = 0.05
    max_time_s: float = 10_000.0
    seed: int = 0
