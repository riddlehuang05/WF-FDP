# WF-FDP selected results

Reproducibility materials for *Personalized functional prediction with private heterogeneity estimation and spectral precision allocation* by Mingyu Huang and Xiao Han. The figure and table numbers follow manuscript revision R2. Reconstruction starts from the saved score and figure-data CSVs supplied here. It covers aggregation, reference selection, and rendering. All commands work offline after installation.

## Rebuild

Use Python 3.12 in a fresh environment. Run from this directory.

```sh
python -m pip install -r requirements.txt
python -B scripts/rebuild.py --output build
```

The script verifies the inputs against [data/SHA256SUMS](data/SHA256SUMS), checks the matched score grids and Figure 4 site counts and profiles, and writes two CSVs and both figures as PDF and PNG under the output directory. The figures use the archived plotting geometry and editable PDF text. Rendered files can vary with the platform and fonts.

| Manuscript item | Included input | Outputs and calculation |
| --- | --- | --- |
| Figure 3 and Table S37 | `data/canonical_scores.csv` | `benchmark_rmse_eight_methods.pdf` / `.png` and `table_s37.csv`. Arithmetic mean RMSE for eight methods over 30 matched privacy draws per outcome and tier. Figure 3 shows Electricity and Traffic. Table S37 also includes both pollutants at the same 12 Beijing stations. |
| Table S41 | `data/tight_proxy_scores.csv` | `table_s41.csv`. At the working proxy multiplier of 1, compare tier-adaptive (TA) RMSE with the lowest mean among one-round DL, PM, and quasi-REML over 15 matched repetition indices per fixed 370-site holdout. |
| Figure 4 | `data/site_rmse_reduction.csv`, `data/prediction_profiles.csv`, `data/mode_privacy_shares.csv` | `paired_site_gains_and_daily_profiles.pdf` / `.png`. Reconstruct site-gain distributions, two illustrative processed curves, and spectral shares of the final privacy cap. |

## What the archived values represent

In Figure 3 and Table S37 the two two-stage fits use the same concentrated pilot schedule. The six one-shot fits use a single full-budget mean release under the same site caps. Strict denotes sites assigned epsilon = 0.25. The reduction is 100 times one minus the ratio of mean RMSEs. The reference is chosen independently for each fixed outcome and tier using the lowest observed one-shot mean. The CSV also lists both labels when they tie to numerical tolerance. The draws vary privacy noise conditional on the observed holdouts, sites, and tier assignments.

Table S41 is a separate protocol with TA pilot shares of 0, 0.15, and 0.15 for the strict, medium, and relaxed tiers. Its traffic result uses a 370-sensor subset. The figures in the manuscript are rounded from the recomputed means. The reported reductions in Table S41 are 11.57% and 4.61% for Smart-Grid and the traffic subset.

Figure 4 uses a saved mean paired RMSE gain for each site over 30 privacy draws. The references are Decoupled-EB for Electricity and coordinatewise NPMLE for Traffic. The plotted site in each network is the lower median of the strict sites ranked by the saved gain, with ties broken by site index. At those sites the hourly ordinates are the saved processed holdout mean and pointwise prediction medians on the log-transformed, smoothed and clipped scale. The cap shares are already averaged by tier and mode over sites and draws. The raincloud geometry follows [Allen et al., Figure 4](https://doi.org/10.12688/wellcomeopenres.15191.2).

The reconstruction omits data ingestion, model fitting, privacy-noise generation, and original prediction replay. The included data are scores, summary curve ordinates, and cap shares for the displayed analyses.

## Public source datasets

These archives document the provenance of the supplied results. Downloading them is optional and outside the rebuild above.

- ElectricityLoadDiagrams20112014, Artur Trindade, UCI Machine Learning Repository. [Dataset DOI](https://doi.org/10.24432/C58C86)
- Traffic Hourly Dataset, version 3, Godahewa, Bergmeir, Webb, Hyndman, and Montero-Manso, Zenodo. [Dataset record](https://zenodo.org/records/4656132)
- Beijing Multi-Site Air-Quality Data, Song Chen, UCI Machine Learning Repository. [Dataset DOI](https://doi.org/10.24432/C5RK5G)

The supplied code is under the [MIT license](LICENSE).
