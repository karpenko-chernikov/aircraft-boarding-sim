# Aircraft boarding simulator

Agent-based model of a narrow-body cabin: one aisle, seat interference, overhead-bin delay, and six boarding policies used by airlines.

The question the code answers is **which queueing rule actually shortens boarding**, once people cannot pass each other in the aisle and window passengers must wait for aisle passengers to stand up.

## Model

Cabin geometry is a 2-D lattice in units of seat pitch:

```
window  middle  aisle  |aisle|  aisle  middle  window
  L2      L1      L0   |     |   R0      R1      R2
```

Each passenger is a finite-state agent:

| State | What happens |
|---|---|
| `wait_entrance` | Hold at the door until the first aisle cell is free |
| `in_aisle` | Walk toward the assigned row; keep a minimum gap to the person ahead |
| `placing_baggage` | Block the aisle for a fixed time (default 12 s) |
| `wait_for_clear` | If someone already sits between this passenger and the aisle, those people stand up |
| `row` / `seated` | Walk into the seat; sit |

Rear-door boarding (`two-door`) uses `direction = -1` for the back half of the cabin.

Physical speeds (0.9 m/s in the aisle, 0.3 m/s in the row, 0.5 m gap) are converted to lattice units with pitch 0.80 m. Time is integrated with a 50 ms Euler step.

This is a **kinematic congestion model**, not a full social-force simulation: there is no overtaking, no bin-capacity limit in the default run, and baggage time is constant.

## Strategies

| Name | Queue |
|---|---|
| `random` | Uniform shuffle (unassigned boarding) |
| `back-to-front` | Rear blocks of 5 rows board first |
| `outside-in` | Windows, then middle, then aisle |
| `reverse-pyramid` | Rear windows first, front aisle last |
| `wilma` | Window–middle–aisle, interleaved |
| `two-door` | Front half through the front door, rear half through the rear door |

## Install and run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# one cabin
python -m boarding.cli run --strategy wilma --rows 30

# Monte-Carlo comparison + bar chart
python -m boarding.cli compare --rows 25 --runs 24 --out output/strategy_times.png

pytest
```

Typical ordering on a 3-3 cabin (mean boarding time, 25 rows, 24 seeds): WilMA / reverse-pyramid / outside-in beat random; back-to-front is often **worse** than random because it packs the aisle with people who all stop in nearby rows. That is the same qualitative result as Van Landeghem & Beelaerts (2002) and Steffen (2008).

## Layout

```
boarding/
  config.py        cabin + integrator parameters
  passenger.py     agent + aisle / seat-interference rules
  strategies.py    six boarding-order generators
  simulation.py    one run → total time
  compare.py       multiprocessing Monte-Carlo
  plots.py         mean ± p16…p84 bar chart
  cli.py           `run` and `compare`
tests/
```

## Assumptions worth knowing

- One person occupies one aisle cell; no overtaking.
- Seat interference is sequential: aisle passengers stand into the aisle and wait, then sit back in reverse order.
- `two-door` assumes the rear door is always available (not true on every gate).
- Times are **model seconds**, calibrated to walking speeds from the literature, not to a specific aircraft type.

## License

MIT
