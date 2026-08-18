from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from .config import CabinConfig

Side = Literal["L", "R"]
State = Literal[
    "wait_entrance",
    "in_aisle",
    "placing_baggage",
    "wait_for_clear",
    "row",
    "exiting_to_aisle",
    "yielding",
    "waiting_to_return",
    "returning_to_seat",
    "returning_to_seat_row",
    "finalizing",
    "seated",
    "pre_exit",
]


def aisle_x(cabin: CabinConfig) -> float:
    return cabin.left_seats + 0.5


def seat_x(cabin: CabinConfig, side: Side, idx: int) -> float:
    if side == "L":
        return (cabin.left_seats - 1 - idx) + 0.5
    return (cabin.left_seats + 1) + idx + 0.5


def row_y(row: int) -> float:
    return row + 0.5


@dataclass
class Passenger:
    pid: int
    target_row: int
    side: Side
    seat_idx: int
    direction: int = 1  # +1 front door, -1 rear door
    x: float = 0.0
    y: float = 0.0
    state: State = "wait_entrance"
    baggage_timer: float = 0.0
    blockers: list[Passenger] = field(default_factory=list)
    blocker_index: int = 0
    return_index: int = 0

    def reset(self, cabin: CabinConfig, start_y: float) -> None:
        self.x = aisle_x(cabin)
        self.y = start_y
        self.state = "wait_entrance"
        self.baggage_timer = cabin.baggage_time_s
        self.blockers = []
        self.blocker_index = 0
        self.return_index = 0

    def is_in_aisle_column(self, cabin: CabinConfig) -> bool:
        return abs(self.x - aisle_x(cabin)) < 0.5

    def update(
        self,
        dt: float,
        cabin: CabinConfig,
        everyone: list[Passenger],
        seats: dict[str, list[list[Passenger | None]]],
    ) -> None:
        if self.state == "seated":
            return
        ax = aisle_x(cabin)
        if self.state == "wait_entrance":
            entrance_row = 0 if self.direction == 1 else cabin.rows - 1
            ey = row_y(entrance_row)
            blocked = any(
                p is not self
                and p.state not in ("wait_entrance", "seated")
                and abs(p.x - ax) < 0.6
                and abs(p.y - ey) < 1.5
                for p in everyone
            )
            if not blocked:
                self.y = ey
                self.x = ax
                self.state = "in_aisle"
            return

        if self.state == "in_aisle":
            target = row_y(self.target_row)
            step = cabin.aisle_speed * dt
            if self.direction == 1:
                if self.y < target:
                    new_y = min(self.y + step, target)
                    new_y = self._respect_gap(cabin, everyone, new_y, going_down=True)
                    self.y = new_y
                if abs(self.y - target) < step:
                    self.y = target
                    self.state = "placing_baggage"
                    self.baggage_timer = cabin.baggage_time_s
            else:
                if self.y > target:
                    new_y = max(self.y - step, target)
                    new_y = self._respect_gap(cabin, everyone, new_y, going_down=False)
                    self.y = new_y
                if abs(self.y - target) < step:
                    self.y = target
                    self.state = "placing_baggage"
                    self.baggage_timer = cabin.baggage_time_s
            return

        if self.state == "placing_baggage":
            self.baggage_timer -= dt
            if self.baggage_timer <= 0:
                self._try_board(cabin, seats)
            return

        if self.state == "wait_for_clear":
            if self.blocker_index < len(self.blockers):
                b = self.blockers[self.blocker_index]
                if b.state == "pre_exit":
                    b.state = "exiting_to_aisle"
                elif b.state == "yielding":
                    self.blocker_index += 1
            else:
                self.state = "row"
            return

        if self.state == "row":
            self._walk_to(seat_x(cabin, self.side, self.seat_idx), cabin.row_speed * dt)
            if abs(self.x - seat_x(cabin, self.side, self.seat_idx)) < 1e-9:
                self._sit(cabin, seats)
            return

        if self.state == "exiting_to_aisle":
            self._walk_to(ax, cabin.row_speed * dt)
            if abs(self.x - ax) < 1e-9:
                self.state = "yielding"
            return

        if self.state in ("yielding", "waiting_to_return"):
            return

        if self.state == "returning_to_seat":
            if abs(self.x - ax) > 0.01:
                self._walk_to(ax, cabin.row_speed * dt)
                return
            self.state = "returning_to_seat_row"
            return

        if self.state == "returning_to_seat_row":
            self._walk_to(seat_x(cabin, self.side, self.seat_idx), cabin.row_speed * dt)
            if abs(self.x - seat_x(cabin, self.side, self.seat_idx)) < 1e-9:
                self._sit(cabin, seats)
            return

        if self.state == "finalizing":
            if self.return_index < len(self.blockers):
                b = self.blockers[-(self.return_index + 1)]
                if b.state == "waiting_to_return":
                    b.state = "returning_to_seat"
                elif b.state == "seated":
                    self.return_index += 1
            else:
                self.state = "seated"

    def _respect_gap(
        self,
        cabin: CabinConfig,
        everyone: list[Passenger],
        new_y: float,
        going_down: bool,
    ) -> float:
        gap = cabin.min_aisle_gap
        ax = aisle_x(cabin)
        for p in everyone:
            if p is self or p.state in ("wait_entrance", "seated"):
                continue
            if abs(p.x - ax) >= 0.5:
                continue
            if going_down and p.y > self.y:
                new_y = min(new_y, p.y - gap)
            if not going_down and p.y < self.y:
                new_y = max(new_y, p.y + gap)
        return new_y

    def _walk_to(self, target_x: float, step: float) -> None:
        if abs(self.x - target_x) <= step:
            self.x = target_x
        elif self.x < target_x:
            self.x += step
        else:
            self.x -= step

    def _try_board(
        self,
        cabin: CabinConfig,
        seats: dict[str, list[list[Passenger | None]]],
    ) -> None:
        side_seats = seats[self.side][self.target_row]
        blockers = [side_seats[idx] for idx in range(self.seat_idx) if side_seats[idx] is not None]
        if blockers:
            self.blockers = blockers  # type: ignore[assignment]
            self.blocker_index = 0
            self.return_index = 0
            for b in blockers:
                b.state = "pre_exit"
            self.state = "wait_for_clear"
        else:
            self.state = "row"

    def _sit(
        self,
        cabin: CabinConfig,
        seats: dict[str, list[list[Passenger | None]]],
    ) -> None:
        seats[self.side][self.target_row][self.seat_idx] = self
        self.x = seat_x(cabin, self.side, self.seat_idx)
        self.y = row_y(self.target_row)
        if self.blockers:
            self.state = "finalizing"
            self.return_index = 0
            for b in self.blockers:
                b.state = "waiting_to_return"
        else:
            self.state = "seated"
