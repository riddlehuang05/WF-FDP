"""Rebuild Figures 3 and 4 and Tables S37 and S41 from saved result data."""

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from math import fsum, isclose, isfinite
from pathlib import Path

import plot_figure3
import plot_figure4
from matplotlib import rc_context


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTCOMES = {
    "Electricity": (370, 124),
    "Traffic": (862, 288),
    "Beijing_NO2": (12, 4),
    "Beijing_PM2.5": (12, 4),
}
TIERS = ("Overall", "Strict")
TABLE_METHODS = {
    "Concentrated": "Cross-fitted",
    "Arm A concentrated": "Pooled",
    "One-shot DL": "DL",
    "One-shot REML": "REML",
    "One-shot cwNPMLE": "cNPMLE",
    "One-shot multivariate NPMLE": "mNPMLE",
    "Decoupled-EB": "DecEB",
    "Thresh-DecEB": "T-DecEB",
}


def read_rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_rows(path, header, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=header, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def verify_inputs():
    manifest = (DATA / "SHA256SUMS").read_text(encoding="ascii")
    for line in manifest.splitlines():
        expected, name = line.split("  ", 1)
        if sha256((DATA / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Checksum mismatch for {name}")


def aggregate_s37():
    cells = defaultdict(dict)
    for row in read_rows("canonical_scores.csv"):
        key = (row["outcome"], row["tier"], row["method"])
        draw, score = int(row["draw"]), float(row["rmse"])
        if draw in cells[key] or not isfinite(score) or score < 0:
            raise ValueError(f"Duplicate or invalid score for {key}, draw {draw}")
        cells[key][draw] = score

    if len(cells) != len(OUTCOMES) * len(TIERS) * len(TABLE_METHODS):
        raise ValueError("Unexpected Table S37 cell count")
    figures, table = {}, []
    for outcome, sizes in OUTCOMES.items():
        focus_draws = cells[outcome, "Overall", "Concentrated"].keys()
        if len(focus_draws) != 30:
            raise ValueError(f"Expected 30 draws for {outcome}")
        for tier, sites in zip(TIERS, sizes, strict=True):
            means = {}
            for method in TABLE_METHODS:
                key = (outcome, tier, method)
                draws = cells[key]
                if draws.keys() != focus_draws:
                    raise ValueError(f"Unmatched draw IDs for {key}")
                means[method] = fsum(draws.values()) / len(draws)
                figures[key] = {"n_sites": sites, "mean_rmse": means[method]}

            one_shot = {m: means[m] for m in plot_figure3.ONE_SHOT}
            reference = min(one_shot.values())
            best = [TABLE_METHODS[m] for m, score in one_shot.items()
                    if isclose(score, reference, rel_tol=0, abs_tol=1e-12)]
            reduction = 100 * (reference - means["Concentrated"]) / reference
            figures[outcome, tier, "Concentrated"]["cross_fitted_rmse_reduction_pct"] = reduction
            table.append({
                "Outcome": outcome, "Tier": tier, "Sites": sites, "Draws": len(focus_draws),
                **{label: means[method] for method, label in TABLE_METHODS.items()},
                "Lowest-mean one-shot": " / ".join(best), "Reference RMSE": reference,
                "Cross-fitted reduction (%)": reduction,
            })
    return figures, table


def aggregate_s41():
    labels = {"dec_dl": "DL", "dec_pm": "PM", "dec_reml": "quasi-REML"}
    networks = {"Smart-Grid": "Smart-Grid", "Traffic Hourly": "Traffic subset"}
    ta = "split_pp_rwf_ta"
    cells = defaultdict(dict)
    for row in read_rows("tight_proxy_scores.csv"):
        key = (row["dataset"], row["method_key"])
        seed, score = int(row["seed"]), float(row["all_rmse"])
        if (float(row["kappa_pub"]) != 1 or int(row["S"]) != 370
                or key[0] not in networks or key[1] not in (*labels, ta)
                or seed in cells[key] or not isfinite(score) or score < 0):
            raise ValueError(f"Unexpected Table S41 row: {row}")
        if key[1] in labels and not (isfinite(float(row["tau2_sum"])) and float(row["tau2_sum"]) > 0):
            raise ValueError(f"Expected positive summed fitted variance: {row}")
        cells[key][seed] = score

    table = []
    for dataset, label in networks.items():
        means = {}
        for method in (*labels, ta):
            draws = cells[dataset, method]
            if draws.keys() != set(range(15)):
                raise ValueError(f"Unmatched S41 draw IDs for {dataset}, {method}")
            means[method] = fsum(draws.values()) / len(draws)
        best = min(labels, key=means.__getitem__)
        table.append({
            "Network": label, "Sites": 370, "Draws": 15,
            "TA RMSE": means[ta], "One-round reference": labels[best],
            "Reference RMSE": means[best], "Reduction (%)": 100 * (1 - means[ta] / means[best]),
        })
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build",
                        help="Directory for the generated CSV, PDF and PNG files.")
    output = parser.parse_args().output.resolve()
    verify_inputs()
    figure3, table37 = aggregate_s37()
    table41 = aggregate_s41()
    gains, selected = plot_figure4.read_gains(DATA)
    profiles = plot_figure4.read_profiles(DATA, selected)
    output.mkdir(parents=True, exist_ok=True)
    write_rows(output / "table_s37.csv", list(table37[0]), table37)
    write_rows(output / "table_s41.csv", list(table41[0]), table41)
    with rc_context():
        plot_figure3.draw(figure3, output)
    with rc_context():
        plot_figure4.draw(gains, profiles, selected, output, DATA)
    print(f"Rebuilt Figures 3 and 4 and Tables S37 and S41 in {output}")


if __name__ == "__main__":
    main()
