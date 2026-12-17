# WF-FDP

Materials for **Empirical Bayes prediction of site mean curves under record-level differential privacy**, by Mingyu Huang and Xiao Han.

The repository provides saved prediction scores, processed curve summaries, and Python scripts for rebuilding the seven-method benchmark, site-level prediction figure, and corresponding RMSE table. Start with the commands below, then use the table to locate the data behind each result.

## Reproduce the figures and table

Use Python 3.12 in a fresh environment. Run from this directory.

```sh
python -m pip install -r requirements.txt
python -B scripts/rebuild.py --output build
```

The command reads the CSV files in `data/`, verifies their checksums, aggregates the matched scores, and writes one summary CSV and both figures as PDF and PNG to `build/`.

| Manuscript item | Included input | Outputs and calculation |
| --- | --- | --- |
| Figure 2 and Table S11 | `data/canonical_scores.csv` | `benchmark_rmse_seven_methods.pdf` / `.png` and `table_s11.csv`. Arithmetic mean RMSE for seven distinct methods over 30 matched privacy draws per outcome and tier. Figure 2 shows Electricity and Traffic. Table S11 also includes both pollutants at the same 12 Beijing stations. |
| Figure 3 | `data/site_rmse_reduction.csv`, `data/prediction_profiles.csv`, `data/mode_privacy_shares.csv` | `paired_site_gains_and_daily_profiles.pdf` / `.png`. Reconstruct site-gain distributions, two illustrative processed curves, and spectral shares of the final privacy cap. |

## Read the results

The input scores retain eight labels for seven distinct procedures. Under the single-release protocol, DL and standard Decoupled-EB use the same variance estimate and shrinkage rule. The script verifies agreement for every matched draw within an absolute RMSE tolerance of 1e-10 and reports the DL scores once as DL/DecEB. The thresholded variant (T-DecEB) remains a separate procedure.

In Figure 2 and Table S11 the two two-stage fits use the same concentrated pilot schedule. The five distinct one-shot fits use a single full-budget mean release under the same site caps. Strict denotes sites assigned epsilon = 0.25. The reduction is 100 times one minus the ratio of mean RMSEs. The reference is chosen independently for each fixed outcome and tier using the lowest observed one-shot mean. The output lists all distinct procedures tied within an absolute tolerance of 1e-12. The draws vary privacy noise conditional on the observed holdouts, sites, and tier assignments.

Figure 3 uses a saved mean paired RMSE gain for each site over 30 privacy draws. The references are DL/DecEB for Electricity and coordinatewise NPMLE for Traffic. The plotted site in each network is the lower median of the strict sites ranked by the saved gain, with ties broken by site index. At those sites the hourly ordinates are the saved processed holdout mean and pointwise prediction medians on the log-transformed, smoothed and clipped scale. The cap shares are already averaged by tier and mode over sites and draws. The raincloud geometry follows [Allen et al., Figure 4](https://doi.org/10.12688/wellcomeopenres.15191.2).

## Repository contents

- `data/`: saved prediction scores and processed figure data, with `SHA256SUMS` for input verification.
- `scripts/rebuild.py`: aggregation and rendering entry point.
- `scripts/plot_benchmark.py`: seven-method RMSE comparison.
- `scripts/plot_site_profiles.py`: paired site gains, daily profiles, and mode-level precision shares.
- `requirements.txt`: Python dependencies.

The rebuild starts from the supplied score and curve-summary CSVs. Each output can be traced to the inputs listed above.

## Public source datasets

The following public records describe the source data used in the experiments.

- ElectricityLoadDiagrams20112014, Artur Trindade, UCI Machine Learning Repository. [Dataset DOI](https://doi.org/10.24432/C58C86)
- Traffic Hourly Dataset, version 3, Godahewa, Bergmeir, Webb, Hyndman, and Montero-Manso, Zenodo. [Dataset record](https://zenodo.org/records/4656132)
- Beijing Multi-Site Air-Quality Data, Song Chen, UCI Machine Learning Repository. [Dataset DOI](https://doi.org/10.24432/C5RK5G)

The supplied code is under the [MIT license](LICENSE).
