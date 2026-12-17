"""Rebuild Figures 1–5 and Table S11 from saved result data."""

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from math import fsum, isclose, isfinite
from pathlib import Path

import plot_mechanism
import plot_comparisons
import plot_benchmark
import plot_site_profiles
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
TABLE_METHODS = {key: label for key, (label, _) in plot_benchmark.METHODS.items()}
INPUT_METHODS = (*TABLE_METHODS, "Decoupled-EB")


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


def aggregate_s11():
    cells = defaultdict(dict)
    for row in read_rows("canonical_scores.csv"):
        key = (row["outcome"], row["tier"], row["method"])
        draw, score = int(row["draw"]), float(row["rmse"])
        if draw in cells[key] or not isfinite(score) or score < 0:
            raise ValueError(f"Duplicate or invalid score for {key}, draw {draw}")
        cells[key][draw] = score

    if len(cells) != len(OUTCOMES) * len(TIERS) * len(INPUT_METHODS):
        raise ValueError("Unexpected Table S11 cell count")
    figures, table = {}, []
    for outcome, sizes in OUTCOMES.items():
        focus_draws = cells[outcome, "Overall", "Concentrated"].keys()
        if len(focus_draws) != 30:
            raise ValueError(f"Expected 30 draws for {outcome}")
        for tier, sites in zip(TIERS, sizes, strict=True):
            means = {}
            for method in INPUT_METHODS:
                key = (outcome, tier, method)
                draws = cells[key]
                if draws.keys() != focus_draws:
                    raise ValueError(f"Unmatched draw IDs for {key}")
                if method == "Decoupled-EB":
                    dl = cells[outcome, tier, "One-shot DL"]
                    if any(not isclose(draws[d], dl[d], rel_tol=0, abs_tol=1e-10)
                           for d in focus_draws):
                        raise ValueError(f"DL and DecEB disagree for {outcome}, {tier}")
                    continue
                means[method] = fsum(draws.values()) / len(draws)
                figures[key] = {"n_sites": sites, "mean_rmse": means[method]}

            one_shot = {m: means[m] for m in plot_benchmark.ONE_SHOT}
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build",
                        help="Directory for the generated CSV, PDF and PNG files.")
    output = parser.parse_args().output.resolve()
    verify_inputs()
    figure2, table11 = aggregate_s11()
    gains, selected = plot_site_profiles.read_gains(DATA)
    profiles = plot_site_profiles.read_profiles(DATA, selected)
    output.mkdir(parents=True, exist_ok=True)
    write_rows(output / "table_s11.csv", list(table11[0]), table11)
    with rc_context():
        plot_mechanism.draw(output)
        plot_comparisons.draw(DATA,output)
        plot_benchmark.draw(figure2, output, read_rows("canonical_scores.csv"))
    with rc_context():
        plot_site_profiles.draw(gains, profiles, selected, output, DATA)
    print(f"Rebuilt Figures 1–5 and Table S11 in {output}")


if __name__ == "__main__":
    main()
