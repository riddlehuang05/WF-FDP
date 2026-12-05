"""Generate zero-origin holdout RMSE bars and a paired-design benchmark summary."""


import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter


STEM = "benchmark_rmse_eight_methods"
SIZE_MM = (165, 110)
LARGE_NETWORKS = ("Electricity", "Traffic")
TEAL = "#216478"
ORANGE = "#B56337"
GRAY = "#A8ADB2"
INK = "#273239"
RULE = "#DADEE0"
OUTCOMES = {
    "Electricity": "Electricity",
    "Traffic": "Traffic",
    "Beijing_NO2": "Beijing NO₂",
    "Beijing_PM2.5": "Beijing PM₂.₅",
}
TIERS = ("Overall", "Strict")
METHODS = {
    "Concentrated": ("Cross-fitted", TEAL, "canonical_pooling_comparison"),
    "Arm A concentrated": ("Full-network fit", TEAL, "canonical_pooling_comparison"),
    "One-shot DL": ("DL", GRAY, "multivariate_npmle_audit"),
    "One-shot REML": ("REML", GRAY, "multivariate_npmle_audit"),
    "Decoupled-EB": ("Decoupled-EB", GRAY, "canonical_one_shot_eb"),
    "Thresh-DecEB": ("Thresh-DecEB", GRAY, "canonical_one_shot_eb"),
    "One-shot cwNPMLE": ("cwNPMLE", GRAY, "multivariate_npmle_audit"),
    "One-shot multivariate NPMLE": ("mNPMLE", ORANGE, "multivariate_npmle_audit"),
}
ONE_SHOT = tuple(METHODS)[2:]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def draw_reduction(ax, groups, show_ticks):
    ax.set(xlim=(-1, 24), ylim=(-0.04, 1), yticks=[])
    ax.spines["bottom"].set_visible(show_ticks)
    ax.axvline(0, color="#8C969B", linewidth=0.85, zorder=1)
    for y, tier, record in zip((0.62, 0.19), TIERS, groups, strict=True):
        value = float(record["cross_fitted_rmse_reduction_pct"])
        require(-34 < value < 24, f"Reduction outside the displayed range for {tier}.")
        ax.plot([0, value], [y, y], color=TEAL, linewidth=1.2, solid_capstyle="butt")
        ax.plot(value, y, "o", color=TEAL, markersize=3.5)
        label = f"{value:+.1f}%".replace("-", "−")
        ax.text(0.015, y + 0.075, tier, transform=ax.get_yaxis_transform(),
                va="bottom", fontsize=7.1)
        ax.text(0.985, y + 0.075, label, transform=ax.get_yaxis_transform(),
                va="bottom", ha="right", color=TEAL, fontsize=7.6, weight="semibold")
    if show_ticks:
        ax.set_xticks([0, 10, 20], ["0", "10", "20"])
        ax.tick_params(axis="x", length=2.3, width=0.55, pad=2.5)
    else:
        ax.set_xticks([])


def draw(data, output):
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7.3, "text.color": INK,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.edgecolor": RULE, "axes.linewidth": 0.55,
        "pdf.fonttype": 42, "axes.axisbelow": True,
    })
    fig, axes = plt.subplots(len(LARGE_NETWORKS), 3, figsize=tuple(mm / 25.4 for mm in SIZE_MM),
                             gridspec_kw={"width_ratios": (1, 1, 0.76)})
    fig.subplots_adjust(left=0.183, right=0.972, bottom=0.13, top=0.85,
                        wspace=0.21, hspace=0.46)
    labels = [v[0] for v in METHODS.values()]
    colors = [v[1] for v in METHODS.values()]
    y = [i if i < 2 else i + 0.23 for i in range(len(METHODS))]

    for col, tier in enumerate(TIERS):
        box = axes[0, col].get_position()
        fig.text((box.x0 + box.x1) / 2, 0.967, tier, ha="center", weight="bold", size=9.7)
    box = axes[0, 2].get_position()
    gain_center = (box.x0 + box.x1) / 2
    fig.text(gain_center, 0.967, "RMSE reduction", ha="center", weight="bold", size=9.2)
    fig.text(gain_center, 0.925, "vs best one-shot", ha="center", size=7.5)
    for row, dataset in enumerate(LARGE_NETWORKS):
        label = OUTCOMES[dataset]
        values = [[float(data[(dataset, tier, m)]["mean_rmse"]) for m in METHODS] for tier in TIERS]
        top = max(map(max, values))
        upper = top * 1.045
        ticks = [t for t in MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10])
                 .tick_values(0, upper) if 0 <= t <= upper]
        for col, (tier, ax) in enumerate(zip(TIERS, axes[row, :2], strict=True)):
            ax.barh(y, values[col], color=colors, height=0.73, edgecolor="none", zorder=2)
            ax.set(ylim=(y[-1] + 0.52, -0.50), yticks=y, xlim=(0, upper), xticks=ticks)
            ax.xaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
            ax.set_yticklabels(labels if col == 0 else [])
            ax.tick_params(axis="y", length=0, pad=4)
            ax.tick_params(axis="x", length=2.3, width=0.55, pad=2.5)
            ax.grid(axis="x", linewidth=0.55, color=RULE)
            n_sites = data[(dataset, tier, next(iter(METHODS)))]["n_sites"]
            ax.text(1, 1.06, f"n = {n_sites}", transform=ax.transAxes,
                    ha="right", va="bottom", fontsize=7.0)
        box = axes[row, 0].get_position()
        fig.text(0.027, box.y1 + 0.015, label, weight="bold", size=8.8)
        draw_reduction(axes[row, 2],
                       [data[(dataset, tier, "Concentrated")] for tier in TIERS],
                       show_ticks=row == len(LARGE_NETWORKS) - 1)

    left, right = (ax.get_position() for ax in axes[-1, :2])
    fig.supxlabel("Mean holdout RMSE", x=(left.x0 + right.x1) / 2, y=0.028, size=8.5)
    fig.text(gain_center, 0.028, "Reduction (%)", ha="center", size=8.5)
    fig.savefig(output / f"{STEM}.pdf",
                metadata={"Title": "Canonical holdout RMSE by method", "CreationDate": None})
    fig.savefig(output / f"{STEM}.png", dpi=300)
    plt.close(fig)
