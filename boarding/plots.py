from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from .compare import StrategyStats


def plot_strategy_means(stats: list[StrategyStats], out: Path) -> None:
    names = [s.strategy for s in stats]
    means = [s.mean_s / 60.0 for s in stats]
    err_lo = [(s.mean_s - s.p16_s) / 60.0 for s in stats]
    err_hi = [(s.p84_s - s.mean_s) / 60.0 for s in stats]

    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.barh(names, means, xerr=[err_lo, err_hi], color="#3D6FBF", alpha=0.9, capsize=3)
    ax.set_xlabel("Boarding time, minutes (mean ± p16…p84)")
    ax.set_title(f"Narrow-body cabin, {stats[0].rows} rows, {stats[0].n} runs each")
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=140)
    plt.close(fig)
