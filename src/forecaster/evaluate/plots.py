"""Static report charts (PNG). Palette: reference dataviz palette, light surface."""

from __future__ import annotations

from pathlib import Path

SURFACE, TEXT, TEXT_2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
SERIES_1 = "#257de0"


def reliability_grid(ev: dict, path: Path) -> Path | None:
    """2x5 small multiples: mean forecast vs observed yes-rate per 0.1 bin, for each question's chosen method.

    Marker area scales with the number of games in the bin; the dashed diagonal is perfect calibration.
    """
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    from forecaster.evaluate.backtest import reliability

    fig, axes = plt.subplots(2, 5, figsize=(15, 6.6), sharex=True, sharey=True, facecolor=SURFACE)
    for ax, (q, scored) in zip(axes.flat, ev["per_q"].items()):
        method = ev["choices"][q]
        t = reliability(scored, f"p_{method}")
        ax.set_facecolor(SURFACE)
        ax.plot([0, 1], [0, 1], ls="--", lw=1, color=TEXT_2, zorder=1)
        ax.plot(t["mean_pred"], t["actual"], lw=2, color=SERIES_1, zorder=2)
        ax.scatter(t["mean_pred"], t["actual"], s=12 + 120 * t["n"] / max(t["n"].max(), 1),
                   color=SERIES_1, edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.set_title(f"{q.upper()}  ({method}, n={len(scored)})", fontsize=10, color=TEXT, loc="left")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xticks([0, 0.5, 1])
        ax.set_yticks([0, 0.5, 1])
        ax.grid(color=GRID, lw=0.8)
        ax.tick_params(colors=TEXT_2, labelsize=9, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    for ax in axes[1]:
        ax.set_xlabel("forecast probability", color=TEXT_2, fontsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel("observed yes-rate", color=TEXT_2, fontsize=9)
    fig.suptitle("Reliability by question (walk-forward backtest). Dashed line = perfectly calibrated; "
                 "marker size = games in bin", color=TEXT, fontsize=11, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=130, facecolor=SURFACE)
    plt.close(fig)
    return path
