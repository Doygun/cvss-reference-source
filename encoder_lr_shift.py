"""Change in the encoder-LR agreement gap when the reference switches from publisher to NIST.
Reads results/, writes results/rev/E2021_2025/encoder_lr_shift.csv. Run from the repository root."""
import csv, gzip, json
from pathlib import Path
import numpy as np

ROOT = Path("results/rev")
OUT = ROOT / "E2021_2025" / "encoder_lr_shift.csv"
CLASSES = np.array(["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"])
MODELS = {"roberta-base": "RoBERTa", "SecureBERT": "SecureBERT", "ModernBERT-base": "ModernBERT"}
PERIODS = {"Jan-Sep 2026": ("temporal_cases.csv", "cve", "prob"),
           "Oct-Nov 2026": ("replication/replication_cases.csv", "ek_cve", "ek_prob")}
LABELS = {"publisher": ("p", "trained_publisher"), "nist": ("n", "trained_nist")}

runs = {}
def run(model, code, seed):
    key = (model, code, seed)
    if key not in runs:
        with gzip.open(ROOT / "_AB" / f"B_{model}_{code}_{seed}.json.gz", "rt") as f:
            runs[key] = json.load(f)
    return runs[key]

rows = []
for period, (cases, ids, probs) in PERIODS.items():
    data = list(csv.DictReader(open(ROOT / "E2021_2025" / cases, encoding="utf8")))
    col = lambda c: np.array([r[c] for r in data])
    pub, nist = col("publisher_tier"), col("nist_tier")
    names, block = np.unique(col("publisher"), return_inverse=True)
    m, n = len(names), len(data)
    draws = np.random.default_rng(42).multinomial(m, np.full(m, 1 / m), size=10000)
    size = np.bincount(block, minlength=m)
    for model, label in MODELS.items():
        for source, (code, lr_col) in LABELS.items():
            lr = col(lr_col)
            hit_p, hit_n = np.zeros(n), np.zeros(n)
            for seed in (1, 2, 3):
                d = run(model, code, seed)
                pred = dict(zip(d[ids], CLASSES[np.asarray(d[probs]).argmax(1)]))
                y = np.array([pred[r["cve"]] for r in data])
                hit_p += (y == pub) / 3
                hit_n += (y == nist) / 3
            gap_p, gap_n = hit_p - (lr == pub), hit_n - (lr == nist)
            total = np.bincount(block, gap_n - gap_p, minlength=m)
            boot = (draws @ total) / (draws @ size)
            low, high = np.quantile(boot, [.025, .975])
            rows.append([period, label, source, n, m] + [round(100 * v, 4) for v in
                        (gap_p.mean(), gap_n.mean(), (gap_n - gap_p).mean(), low, high)])
with open(OUT, "w", newline="", encoding="utf8") as f:
    w = csv.writer(f)
    w.writerow("period encoder training_source n publishers gap_publisher gap_nist shift low high".split())
    w.writerows(rows)
for r in rows: print(*r)
