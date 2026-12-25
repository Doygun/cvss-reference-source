# The Effect of Label Sources on Model Comparisons in CVSS Severity Prediction

This repository reproduces comparisons of fixed CVSS 3.1 predictions under publisher, CISA-ADP and NIST ratings. For each pair, the shift is the Phi minus LR agreement gap under NIST minus the gap under the initial reference. The two pairs cover different records. The comparison of their shifts is descriptive.

## Reproduce the paired analyses

Run these commands from the repository root after installing the requirements. All three analyses use 10,000 publisher-cluster bootstrap draws with seed 42. None requires training a model.

```sh
python -m pip install -r requirements.txt
python encoder_lr_shift.py
python fetch.py
python cisa_reference.py
python paired_contrasts.py
python -m unittest discover
```

The encoder analysis reads the 18 saved runs in `results/rev/_AB/` and the paired LR predictions for January–September and October–November 2026. Its CSV preserves four decimals. Figure 5 uses two decimals for plotting.

The reference analysis checks the original comparisons in `results/paired_cases.csv` and `results/review/publisher_sensitivity.csv` before writing results. It identifies CISA-ADP by `134c704f-9b21-4f2e-91b3-4a467353bcc0`. It also repeats the comparison without publisher scores and after omitting the two largest publishers in the CISA-ADP cohort. Agreement is in percent. Gaps, shifts and their 95% intervals are in percentage points.

`paired_contrasts.py` compares shifts within the same bootstrap draws. It covers direct against formula-derived classes on the 2024 records and NIST training against publisher training on the 2026 records. These contrasts were specified after the original results had been inspected.

If the two December release assets return HTTP 404, `fetch.py` rebuilds the missing feeds from the FKIE Git tag `v2026.12.02-010015` and verifies the uncompressed JSON digests. If you already have the verified inputs, set `CVSS_DATA_DIR` to the directory containing `raw/` and `upstream/` and skip the download.

## Contents

| Path | Content |
|---|---|
| `*.py` (top level) | Data download, record selection, logistic regression training and the analyses of the 2024 and 2026 record sets |
| `colab/` | Notebooks and modules for the encoder and language model runs (Google Colab, GPU) and their analysis |
| `makale/figure_code/` | Six main figures and three supplementary figures |
| `results/` | Derived, record-level and summary results used in the manuscript |

Raw inputs are not included. They are downloaded into `data/` at fixed revisions. `fetch.py` downloads the FKIE CVE-2024 and CVE-2026 feeds, the CISA KEV catalog and the predictions of Dixit, Dong and Li. `history.py` and `rev_data.py` download the dated FKIE snapshots used for training. `scope_audit.py` downloads the CVE List V5 records and `followup.py` the later FKIE records it needs.

## Requirements

Local analyses use Python 3.11 or later with the packages in `requirements.txt` (the versions are those of the environment in which this package was assembled). The Colab notebooks use the packages of the Colab GPU runtime (`torch`, `transformers`, `huggingface_hub`) and install `vllm` and the other packages they need within the notebook. The torch and transformers versions of each encoder run are stored in the `info` field of the `results/rev/_AB/B_*.json.gz` files.

## Full analysis workflow

```
python fetch.py
python history.py training
python history.py benchmark
python benchmark_snapshot.py
python pilot.py
python ranking.py
python temporal.py
python scope_audit.py
python followup.py
python review_contrasts.py
python review_capacity.py
python -m unittest discover
```

The revision analyses use `rev_data.py`, `rev_train.py`, `rev_run_lr.sh`, `rev_agreement.py`, `rev_capacity.py`, `rev_table2.py`, `rev_repl.py` and `rev_encoders.py`. `F2_DRAWS=10000` sets the number of bootstrap draws and the random seed is 42. The encoder runs use `colab/encoders_expanded.ipynb`, and the language model runs use `colab/F2_colab.ipynb`.

## Scripts and outputs

| Script | Main outputs |
|---|---|
| `encoder_lr_shift.py` | `results/rev/E2021_2025/encoder_lr_shift.csv` |
| `cisa_reference.py` | `results/cisa_reference.csv` |
| `paired_contrasts.py` | `results/paired_contrasts.csv` |
| `pilot.py` | `results/accuracy.csv`, `coverage.csv`, `standardized.csv`, `publisher_cells.csv`, `reference_agreement.csv`, `manifest.json` |
| `ranking.py` | `results/paired_cases.csv`, `paired_curve.csv`, `paired_switch.csv`, `paired_omit_publisher.csv`, `paired_publication_year.csv`, `component_groups.csv`, `system_comparison.csv` |
| `benchmark_snapshot.py` | `results/october_snapshot.csv`, `october_scores.csv` |
| `temporal.py` | `temporal_cases.csv`, `temporal_scores.csv`, `temporal_controls.csv`, `temporal_selection.csv`, `temporal_standardized.csv`, `temporal_reweighting.csv`, `temporal_manifest.json` |
| `scope_audit.py` | `results/scope_sample.csv` |
| `followup.py` | `results/day90_cases.csv`, `day90_coverage.csv` |
| `review_contrasts.py` | `review/paired_interaction.csv`, `publisher_sensitivity.csv`, `fixed_workload.csv`, `decision_cost.csv` |
| `rev_agreement.py` | `results/rev/inter_agency.json`, `macro_f1_current.csv` |
| `rev_capacity.py` | `results/rev/capacity_curve_10k.csv` |
| `rev_table2.py` | `results/rev/table2.csv` |
| `rev_repl.py` | `replication/replication_cases.csv`, `replication_lr.json` |
| `rev_encoders.py` | `replication/replication_encoders.csv`, `rev/macro_f1_encoders.csv` |
| `colab/analiz.py` | `colab/deneyA.csv`, `deneyB.csv`, `deneyB_kapsam.csv` |
| `results/rev/rev_baselines_high.py` | `results/rev/E2021_2025/rev/baselines_high.json` |

`results/rev/E2021_2025` holds the main 2026 experiment (training on 46,748 records). `results/` (top level, `review/`, `colab/`) holds the 2024 record set and the 11,096-record training sensitivity setting. `results/rev/E2024_2025` holds the 2024 to 2025 training sensitivity setting, and `results/rev/R2024_10k` the 2024 analyses with 10,000 draws. `results/rev/_A` and `_AB` hold the language model and encoder outputs.

## Tables and result files

Table 1 lists earlier studies and has no result file. Paths below are relative to `results/`. The prefix `E/` stands for `rev/E2021_2025/`.

| Table | Analysis | Inputs |
|---|---|---|
| 2 | Cohort sizes | `manifest.json`, `train_expanded_summary.json`, `E/temporal_manifest.json`, `cisa_reference.csv` |
| 3 | Agreement and miss rates | `rev/table2.csv` |
| 4 | Publisher composition | `review/paired_interaction.csv`, `review/publisher_sensitivity.csv` |
| 5 | Publisher omissions | `review/publisher_sensitivity.csv` |
| 6 | Agreement by reference concordance | Group `paired_cases.csv` by equality of the two reference classes |
| 7 | Eight systems | `system_comparison.csv` |
| 8 | Publisher and CISA-ADP comparisons with NIST | `cisa_reference.csv` |
| 9 | Equal review budgets | `rev/capacity_curve_10k.csv`, `review/fixed_workload.csv` |
| 10 | CVSS component differences | `component_groups.csv` |
| 11 | LR by training source | `E/temporal_scores.csv`, `E/rev/macro_f1_current.csv` |
| 12 | Baselines | `E/temporal_controls.csv`, `E/rev/baselines_high.json` |
| 13 | Training source and architecture | `E/colab/deneyB.csv`, `E/colab/deneyA.csv`, `E/rev/macro_f1_encoders.csv`, `E/review/paired_interaction.csv` |
| 14 | Zero-shot models | `E/colab/deneyA.csv` |
| 15 | Coverage by publisher | `E/temporal_standardized.csv` |
| S1 | Interactions in 14 settings | `review/paired_interaction.csv`, `review/publisher_sensitivity.csv`, `E/review/paired_interaction.csv`, `colab/deneyB.csv`, `E/colab/deneyB.csv`, `E/replication/replication_encoders.csv` |
| S2 | Content gaps with and without VulDB | `E/colab/deneyA.csv` |
| S3 | Paired comparisons | `paired_contrasts.csv` |

## Figures

Run from the repository root. The scripts write SVGs under `makale/figure_code/svg/`. Set `RESULTS` only to override the default results directory. The filenames retain their original numbering. The layouts of Figures 1, 3 and S3 were adjusted by hand after export.

```sh
python makale/figure_code/fig1.py
python makale/figure_code/figs.py
```

| Figure | SVG | Content |
|---|---|---|
| 1 | fig1.svg | Study design |
| 2 | fig2.svg | Publisher and NIST severity classes |
| 3 | fig3.svg | Direct and formula-derived outputs |
| 4 | fig4.svg | Review budgets |
| 5 | fig6.svg | Encoder minus LR shifts from `E/encoder_lr_shift.csv` |
| 6 | fig9.svg | Coverage and agreement from `E/temporal_selection.csv` and `E/colab/deneyB_kapsam.csv` |
| S1 | fig5.svg | Single-component contributions |
| S2 | fig7.svg | Interactions by setting |
| S3 | fig8.svg | Content gaps |

The drawing code uses the bundled font files for text metrics. They are derived from Adobe Source Sans 3 and distributed under the [SIL Open Font License 1.1](makale/figure_code/fonts/LICENSE.md). Install Source Sans 3 for viewing the SVG text. The Lucide icons include their [license notices](makale/figure_code/icons/LICENSE).

## Data sources

- NVD JSON Data Feeds, FKIE CAD: https://github.com/fkie-cad/nvd-json-data-feeds
- Predictions of Dixit, Dong and Li, commit 6b33222: https://github.com/jessiedong01/cvss-cwe-prediction
- CVE List V5, commit 6aa910f4: https://github.com/CVEProject/cvelistV5
- CISA Known Exploited Vulnerabilities: https://github.com/cisagov/kev-data

The record-level results contain values derived from these sources. Their licenses apply to those values.

## License

The code is released under the [MIT License](LICENSE). The license does not cover the bundled fonts and icons or the values in `results/` that come from the data sources above. Those keep their own licenses.
