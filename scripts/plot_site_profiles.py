"""Plot paired site gains and strict-tier daily profiles on the canonical holdouts."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


INPUT = "site_rmse_reduction.csv"
PROFILES = "prediction_profiles.csv"
STEM = "paired_site_gains_and_daily_profiles"
SIZE_MM = (165, 157)
PNG_DPI = 300
COFACTOR = 0.08
NETWORKS = {
    "Electricity": {"counts": (124, 123, 123), "ticks": (-1, -0.3, -0.1, 0, 0.1, 0.3, 1),
                    "limits": (-1.6, 1.8), "baseline": "Decoupled-EB",
                    "curve_limits": (0.5, 1.85), "curve_ticks": (0.5, 1, 1.5)},
    "Traffic": {"counts": (288, 287, 287), "ticks": (-0.08, 0, 0.04, 0.1, 0.2),
                "limits": (-0.105, 0.32), "baseline": "One-shot cwNPMLE",
                "curve_limits": (-1.19, 0.81), "curve_ticks": (-1, -0.5, 0, 0.5)},
}
TIERS = (("Strict", 0.25), ("Medium", 1.0), ("Relaxed", 4.0))
TEAL = "#216478"
ORANGE = "#B56337"
HOLDOUT = "#111111"
INK = "#243139"
AXIS = "#7E8890"
ZERO = "#A6ADB2"


def read_gains(root):
    with (root / INPUT).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    by_group = {(network, tier[1]): {} for network in NETWORKS for tier in TIERS}
    seen = set()
    for row in rows:
        network, site = row["network"], int(row["site"])
        key = (network, float(row["epsilon"]))
        gain = float(row["rmse_reduction"])
        if (network, site) in seen or key not in by_group or not np.isfinite(gain):
            raise ValueError(f"Duplicate or invalid site-gain row: {row}")
        seen.add((network, site))
        by_group[key][site] = gain
    data = {}
    for network, settings in NETWORKS.items():
        for tier, expected in zip(TIERS, settings["counts"], strict=True):
            group = by_group[(network, tier[1])]
            values = np.array([group[site] for site in sorted(group)])
            low, high = settings["limits"]
            if len(values) != expected or not np.all((low < values) & (values < high)):
                raise ValueError(f"Unexpected site count or clipped gain in {network} {tier[0]}.")
            data[(network, tier[1])] = values
    selected = {}
    for network in NETWORKS:
        ranked = sorted(by_group[(network, 0.25)].items(), key=lambda item: (item[1], item[0]))
        index = (len(ranked) - 1) // 2
        site, gain = ranked[index]
        selected[network] = {"site": site, "gain": gain, "strict_rank": index + 1}
    return data, selected


def read_profiles(root, selected):
    with (root / PROFILES).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    groups = {(network, method): {} for network, settings in NETWORKS.items()
              for method in ("Two-stage", settings["baseline"])}
    for row in rows:
        network, method = row["network"], row["method"]
        hour = int(row["hour"])
        key = (network, method)
        if (key not in groups or int(row["site"]) != selected[network]["site"]
                or hour in groups[key]):
            raise ValueError(f"Unexpected or duplicate profile row: {row}")
        values = np.array([float(row[label]) for label in ("observed", "median")])
        if not np.isfinite(values).all():
            raise ValueError(f"Invalid profile ordinates: {row}")
        groups[key][hour] = values

    profiles = {}
    hours = list(range(24))
    for network, settings in NETWORKS.items():
        two, one = (groups[(network, method)] for method in ("Two-stage", settings["baseline"]))
        if set(two) != set(hours) or set(one) != set(hours):
            raise ValueError(f"Incomplete 00:00–23:00 series for {network}.")
        two, one = (np.stack([group[hour] for hour in hours]) for group in (two, one))
        if not np.array_equal(two[:, 0], one[:, 0]):
            raise ValueError(f"Saved holdout profile differs by method for {network}.")
        profiles[network] = {"holdout": two[:, 0], "two_stage": two[:, 1], "one_shot": one[:, 1]}
        low, high = settings["curve_limits"]
        if not all(np.all((low < curve) & (curve < high)) for curve in profiles[network].values()):
            raise ValueError(f"Profile values outside display range for {network}.")
    return profiles


def transform(values):
    return np.arcsinh(np.asarray(values) / COFACTOR)


def number(value):
    return f"{value:g}".replace("-", "−")


def raincloud(ax, values, y, color, rng, limits):
    display = transform(values)
    bandwidth = np.std(display, ddof=1) * len(display) ** (-0.2)
    grid = np.linspace(max(limits[0], display.min() - 3 * bandwidth),
                       min(limits[1], display.max() + 3 * bandwidth), 300)
    density = np.exp(-0.5 * ((grid[:, None] - display) / bandwidth) ** 2).mean(axis=1)
    ax.fill_between(grid, y + 0.10, y + 0.10 + 0.36 * density / density.max(),
                    color=color, alpha=0.18, linewidth=0, zorder=2)
    ax.plot(grid, y + 0.10 + 0.36 * density / density.max(),
            color=color, linewidth=0.75, alpha=0.88, zorder=3)
    ax.scatter(display, y + rng.uniform(-0.28, -0.075, size=len(display)),
               s=4.1, color=color, alpha=0.47, linewidths=0, zorder=3)
    q1, median, q3 = transform(np.quantile(values, [0.25, 0.5, 0.75]))
    ax.plot([q1, q3], [y, y], color=color, linewidth=2.0, solid_capstyle="butt", zorder=4)
    ax.plot([median, median], [y - 0.052, y + 0.052], color=INK, linewidth=1.2, zorder=5)


def draw(data, profiles, selected, output, root):
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 7.6,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.55,
        "xtick.color": INK,
        "ytick.color": INK,
        "pdf.fonttype": 42,
        "path.simplify": False,
    })
    fig, axes = plt.subplots(
        2, 2, figsize=tuple(mm / 25.4 for mm in SIZE_MM), facecolor="white",
        gridspec_kw={"width_ratios": (1.11, 1.0)},
    )
    fig.subplots_adjust(left=0.147, right=0.967, bottom=0.13, top=0.788, wspace=0.34, hspace=0.53)
    left_edge = 0.040
    right_edge = axes[0, 1].get_position().x0
    for x, letter, title in (
        (left_edge, "a", "Site gain distributions"),
        (right_edge, "b", "Daily holdout profiles"),
    ):
        fig.text(x, 0.953, letter, weight="bold", size=9.5)
        fig.text(x + 0.030, 0.953, title, weight="semibold", size=10.0)
    fig.text(left_edge + 0.030, 0.906, "Positive favors two-stage", color=INK, size=7.6)
    handles = [
        Line2D([0], [0], color=color, linestyle=style, linewidth=1.4, label=label)
        for color, style, label in (
            (HOLDOUT, "-", "Holdout mean"), (TEAL, "-", "Two-stage"), (ORANGE, "--", "One-shot")
        )
    ]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.975, 0.930),
               borderaxespad=0, handlelength=1.35, handletextpad=0.38,
               columnspacing=0.65, frameon=False, ncol=3, fontsize=7.2)

    rng = np.random.default_rng(162)
    for (network, settings), (left, right) in zip(NETWORKS.items(), axes, strict=True):
        limit = transform(settings["limits"])
        ticks = transform(settings["ticks"])
        labels = [number(tick) for tick in settings["ticks"]]
        subtitle_y = left.get_position().y1 + 0.024
        fig.text(left_edge, subtitle_y, network, fontsize=9.5, weight="bold")
        fig.text(left.get_position().x0 + (0.045 if network == "Electricity" else 0),
                 subtitle_y, f"{sum(settings['counts'])} sites", fontsize=7.5)
        fig.text(right_edge, subtitle_y, f"Strict tier · site {selected[network]['site']}",
                 fontsize=8, weight="medium")
        left.axvline(0, color=ZERO, linewidth=0.85, zorder=1)

        for y, (_, epsilon) in zip((2, 1, 0), TIERS, strict=True):
            raincloud(left, data[(network, epsilon)], y, TEAL, rng, limit)

        for key, color, style in (
            ("one_shot", ORANGE, "--"), ("two_stage", TEAL, "-"), ("holdout", HOLDOUT, "-")
        ):
            right.plot(np.arange(24), profiles[network][key], color=color, linestyle=style,
                       linewidth=1.3, marker="o" if key == "holdout" else None, markersize=1.6)

        left.set(xlim=limit, ylim=(-0.46, 2.54), xticks=ticks, xticklabels=labels,
                 yticks=(2.04, 1.04, 0.04), yticklabels=[tier[0] for tier in TIERS])
        right.set(xlim=(-0.2, 23.2), ylim=settings["curve_limits"],
                  xticks=(0, 6, 12, 18, 23), xticklabels=("00", "06", "12", "18", "23"),
                  yticks=settings["curve_ticks"])
        for ax in (left, right):
            ax.spines[["top", "right"]].set_visible(False)
            ax.tick_params(length=2.7, width=0.55, pad=2.6)
        left.spines["left"].set_visible(False)
        left.tick_params(axis="y", length=0, pad=6)

    axes[1, 0].set_xlabel("Paired RMSE reduction (asinh scale)", labelpad=4)
    axes[1, 1].set_xlabel("Hour of day", labelpad=4)
    fig.text(0.564, 0.46, "Curve value (processed scale)", rotation=90,
             ha="center", va="center", size=7.7)
    # Preserve the heights of the original panels when adding the spectrum.
    fraction = 119 / SIZE_MM[1]
    def lift(y):
        return 1 - fraction * (1 - y)
    for ax in axes.flat:
        box = ax.get_position()
        ax.set_position([box.x0, lift(box.y0), box.width, box.height * fraction])
    for label in fig.texts:
        x, y = label.get_position()
        label.set_position((x, lift(y)))
    fig.legends[0].set_bbox_to_anchor((0.975, lift(0.930)))
    with (root / "mode_privacy_shares.csv").open(newline="") as stream:
        shares = {(r["network"], float(r["epsilon"]), int(r["mode"])): float(r["final_cap_share"])
                  for r in csv.DictReader(stream)}
    if len(shares) != 72:
        raise ValueError("Expected two networks, three tiers and twelve modes.")
    fig.text(.04, .238, "c   Share of final privacy budget by spectral mode", size=9.2, weight="bold")
    from matplotlib.colors import LinearSegmentedColormap, PowerNorm
    cmap = LinearSegmentedColormap.from_list("share", ["#F5F7F7", "#9CBFC5", TEAL])
    norm = PowerNorm(.5, vmin=0, vmax=1)
    for x, network in zip((.15, .61), NETWORKS, strict=True):
        a = fig.add_axes([x, .099, .35, .095])
        matrix = np.array([[shares[network,e,j] for j in range(1,13)] for _,e in TIERS])
        np.testing.assert_allclose(matrix.sum(axis=1), 1, atol=1e-8)
        mesh = a.pcolormesh(np.arange(13), np.arange(4), matrix, cmap=cmap, norm=norm,
                            edgecolors="white", linewidth=.45)
        a.set_ylim(3,0)
        a.set_title(network, loc="left", size=7.5, pad=2)
        a.set_yticks([.5,1.5,2.5], [name for name,_ in TIERS])
        a.set_xticks([.5,3.5,7.5,11.5], ["1","4","8","12"])
        a.tick_params(length=0, pad=2, labelsize=6.7)
        for spine in a.spines.values():
            spine.set_visible(False)
    cb = fig.colorbar(mesh, cax=fig.add_axes([.37,.033,.30,.011]), orientation="horizontal")
    cb.solids.set_rasterized(False)
    cb.set_ticks([0,.25,1],labels=["0%", "25%", "100%"])
    cb.ax.tick_params(length=2, labelsize=6.5, pad=1)
    cb.outline.set_visible(False)
    fig.savefig(output / f"{STEM}.pdf",
                metadata={"Title": "Paired site gains and daily profiles", "CreationDate": None})
    fig.savefig(output / f"{STEM}.png", dpi=PNG_DPI)
    plt.close(fig)
