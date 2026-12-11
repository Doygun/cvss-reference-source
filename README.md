# The Effect of Reference Source Selection on Model Comparison in CVSS Severity Prediction

Code and derived results for the manuscript of the same title. The analyses compare CVSS 3.1 severity predictions against two references, the NIST score and the score of the organization that published the CVE record.

## Contents

| Path | Content |
|---|---|
| `*.py` (top level) | Data download, record selection, logistic regression training and the analyses of the 2024 and 2026 record sets |
| `colab/` | Notebooks and modules for the encoder and language model runs (Google Colab, GPU) and their analysis |
| `makale/figures.py` | Figures 2 to 6 |
| `results/` | Derived, record-level and summary results used in the manuscript |

Raw inputs are not included. They are downloaded into `data/` at fixed revisions. `fetch.py` downloads the FKIE CVE-2024 and CVE-2026 feeds, the CISA KEV catalog and the predictions of Dixit, Dong and Li. `history.py` and `rev_data.py` download the dated FKIE snapshots used for training. `scope_audit.py` downloads the CVE List V5 records and `followup.py` the later FKIE records it needs.

## Requirements

Local analyses use Python 3.11 or later with the packages in `requirements.txt` (the versions are those of the environment in which this package was assembled). The Colab notebooks use the packages of the Colab GPU runtime (`torch`, `transformers`, `huggingface_hub`) and install `vllm` and the other packages they need within the notebook. The torch and transformers versions of each encoder run are stored in the `info` field of the `results/rev/_AB/B_*.json.gz` files.

## Reproduction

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

| Table | File |
|---|---|
| 2 | `results/rev/table2.csv` |
| 3, 4 | `results/review/publisher_sensitivity.csv`, `results/review/paired_interaction.csv` |
| 6 | `results/system_comparison.csv` |
| 7 | `results/rev/capacity_curve_10k.csv` |
| 9 | `results/rev/E2021_2025/temporal_scores.csv`, `results/rev/E2021_2025/rev/macro_f1_current.csv` |
| 10 | `results/rev/E2021_2025/temporal_controls.csv`, `results/rev/E2021_2025/rev/baselines_high.json` |
| 11 | `results/rev/E2021_2025/colab/deneyB.csv`, `deneyA.csv`, `results/rev/E2021_2025/rev/macro_f1_encoders.csv` |
| 12 | `results/rev/E2021_2025/colab/deneyA.csv` |
| 13 | `results/rev/E2021_2025/temporal_selection.csv` |
| 14 | `results/rev/E2021_2025/temporal_standardized.csv` |

Tables 1 and 8 report record counts. The values of Table 5 are not stored in a separate results file.

## Data sources

- NVD JSON Data Feeds, FKIE CAD: https://github.com/fkie-cad/nvd-json-data-feeds
- Predictions of Dixit, Dong and Li, commit 6b33222: https://github.com/jessiedong01/cvss-cwe-prediction
- CVE List V5, commit 6aa910f4: https://github.com/CVEProject/cvelistV5
- CISA Known Exploited Vulnerabilities: https://github.com/cisagov/kev-data

The record-level results contain values derived from these sources. Their licenses apply to those values.
