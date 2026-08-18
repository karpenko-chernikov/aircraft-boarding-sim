"""Boarding-order generators.

Window seat index is the largest index on each side (furthest from the aisle).
Seat 0 is always the aisle seat.
"""

from __future__ import annotations

import random
from collections.abc import Callable

from .config import CabinConfig
from .passenger import Passenger, row_y

Generator = Callable[[CabinConfig, random.Random], list[Passenger]]


def _all_passengers(cabin: CabinConfig, direction_fn) -> list[Passenger]:
    out: list[Passenger] = []
    pid = 0
    for row in range(cabin.rows):
        for side, count in (("L", cabin.left_seats), ("R", cabin.right_seats)):
            for seat_idx in range(count):
                direction, start_y = direction_fn(row)
                p = Passenger(
                    pid=pid,
                    target_row=row,
                    side=side,  # type: ignore[arg-type]
                    seat_idx=seat_idx,
                    direction=direction,
                )
                p.reset(cabin, start_y)
                out.append(p)
                pid += 1
    return out


def _front_only(row: int) -> tuple[int, float]:
    return 1, row_y(0)


def generate_random(cabin: CabinConfig, rng: random.Random) -> list[Passenger]:
    people = _all_passengers(cabin, lambda row: _front_only(row))
    rng.shuffle(people)
    return people


def generate_back_to_front(
    cabin: CabinConfig, rng: random.Random, block_size: int = 5
) -> list[Passenger]:
    people = _all_passengers(cabin, lambda row: _front_only(row))
    blocks: dict[int, list[Passenger]] = {}
    for p in people:
        blocks.setdefault(p.target_row // block_size, []).append(p)
    result: list[Passenger] = []
    for block in sorted(blocks, reverse=True):
        rng.shuffle(blocks[block])
        result.extend(blocks[block])
    return result


def generate_outside_in(cabin: CabinConfig, rng: random.Random) -> list[Passenger]:
    """Windows first, then middle, then aisle."""
    people = _all_passengers(cabin, lambda row: _front_only(row))

    def category(p: Passenger) -> int:
        n = cabin.seats_on(p.side)
        if p.seat_idx == n - 1:
            return 0
        if p.seat_idx == 0:
            return 2
        return 1

    rng.shuffle(people)
    people.sort(key=category)
    return people


def generate_reverse_pyramid(cabin: CabinConfig, rng: random.Random) -> list[Passenger]:
    """Rear windows board first; aisle/front last. Classic Steffen-adjacent heuristic."""
    people = _all_passengers(cabin, lambda row: _front_only(row))

    def key(p: Passenger) -> float:
        n = cabin.seats_on(p.side)
        window_dist = n - 1 - p.seat_idx
        return -(p.target_row + window_dist) + rng.random() * 1e-6

    people.sort(key=key)
    return people


def generate_wilma(cabin: CabinConfig, rng: random.Random) -> list[Passenger]:
    """Window-middle-aisle with interleaving: one window, one non-window, …"""
    people = _all_passengers(cabin, lambda row: _front_only(row))
    windows = [
        p
        for p in people
        if p.seat_idx == cabin.seats_on(p.side) - 1
    ]
    others = [p for p in people if p not in windows]
    rng.shuffle(windows)
    rng.shuffle(others)
    result: list[Passenger] = []
    while windows or others:
        if windows:
            result.append(windows.pop())
        if others:
            result.append(others.pop())
    return result


def generate_two_door(cabin: CabinConfig, rng: random.Random) -> list[Passenger]:
    """Front half uses the front door, rear half uses the rear door."""
    mid = cabin.rows // 2

    def direction_fn(row: int) -> tuple[int, float]:
        if row < mid:
            return 1, row_y(0)
        return -1, row_y(cabin.rows - 1)

    people = _all_passengers(cabin, direction_fn)
    rng.shuffle(people)
    return people


STRATEGIES: dict[str, Generator] = {
    "random": generate_random,
    "back-to-front": generate_back_to_front,
    "outside-in": generate_outside_in,
    "reverse-pyramid": generate_reverse_pyramid,
    "wilma": generate_wilma,
    "two-door": generate_two_door,
}


def strategy_names() -> list[str]:
    return list(STRATEGIES)
