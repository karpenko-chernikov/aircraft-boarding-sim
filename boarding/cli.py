from __future__ import annotations

import argparse
from pathlib import Path

from .compare import compare_strategies
from .config import CabinConfig, SimConfig
from .plots import plot_strategy_means
from .simulation import run_boarding
from .strategies import strategy_names


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="boarding",
        description="Agent-based aircraft boarding simulator",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Single boarding run")
    p_run.add_argument("--strategy", default="wilma", choices=strategy_names())
    p_run.add_argument("--rows", type=int, default=30)
    p_run.add_argument("--seed", type=int, default=0)
    p_run.add_argument("--left", type=int, default=3)
    p_run.add_argument("--right", type=int, default=3)

    p_cmp = sub.add_parser("compare", help="Monte-Carlo comparison of strategies")
    p_cmp.add_argument("--rows", type=int, default=25)
    p_cmp.add_argument("--runs", type=int, default=24)
    p_cmp.add_argument("--out", type=Path, default=Path("output/strategy_times.png"))

    args = parser.parse_args(argv)

    if args.cmd == "run":
        cabin = CabinConfig(rows=args.rows, left_seats=args.left, right_seats=args.right)
        result = run_boarding(args.strategy, cabin=cabin, sim=SimConfig(seed=args.seed))
        print(
            f"{result.strategy}: {result.n_passengers} pax, "
            f"{result.rows} rows → {result.time_s:.1f} s ({result.time_s/60:.2f} min)"
        )
        return

    stats = compare_strategies(rows=args.rows, runs=args.runs)
    width = max(len(s.strategy) for s in stats)
    print(f"{'strategy':<{width}}  mean±std [min]     median")
    for s in stats:
        print(
            f"{s.strategy:<{width}}  {s.mean_s/60:6.2f}±{s.std_s/60:4.2f}     {s.median_s/60:6.2f}"
        )
    plot_strategy_means(stats, args.out)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
