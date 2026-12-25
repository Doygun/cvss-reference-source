"""Paired differences between shifts that the manuscript otherwise reports separately.
1. Phi-LR shift with direct classes minus the shift with formula-derived classes, and the macro F1 shift.
2. Encoder-LR shift with NIST training minus the shift with publisher training.
Every contrast reuses one set of publisher-cluster draws. Run fetch.py first, then run this from the
repository root. Writes results/paired_contrasts.csv. Specified after the original results were inspected."""
import csv, gzip, json
from pathlib import Path
import numpy as np
from ranking import load_system

CLASSES = np.array(["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"])
ENCODERS = {"roberta-base": "RoBERTa", "SecureBERT": "SecureBERT", "ModernBERT-base": "ModernBERT"}
PERIODS = {"Jan-Sep 2026": ("temporal_cases.csv", "cve", "prob"),
           "Oct-Nov 2026": ("replication/replication_cases.csv", "ek_cve", "ek_prob")}
REV = Path("results/rev")
rows = []

def read(path):
    data = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    return data, lambda c: np.array([r[c] for r in data])

def cluster(publishers, draws=10000):
    names, block = np.unique(publishers, return_inverse=True)
    m = len(names)
    return block, m, np.random.default_rng(42).multinomial(m, np.full(m, 1 / m), size=draws)

def add(sample, name, x, block, m, draws):
    boot = (draws @ np.bincount(block, x, minlength=m)) / (draws @ np.bincount(block, minlength=m))
    rows.append([sample, name, len(x), m] + [round(100 * v, 4) for v in (x.mean(), *np.quantile(boot, [.025, .975]))])

# 2024 identifiers
data, col = read("results/paired_cases.csv")
pub, nist = col("publisher_tier"), col("nist_tier")
block, m, draws = cluster(col("publisher"))
def system(name):
    values, _ = load_system(name)
    return np.array([values[r["cve"]] for r in data])
lr_d, phi_d = system("lr_direct"), system("phi35_lora_direct_test")
lr_f, phi_f = system("lr_formula"), system("phi35_lora_formula_test")
assert (lr_d == col("lr")).all() and (phi_d == col("phi")).all()
hit = lambda pred, ref: (pred == ref).astype(float)
shift = lambda a, b: (hit(a, nist) - hit(b, nist)) - (hit(a, pub) - hit(b, pub))
for name, x in (("direct shift", shift(phi_d, lr_d)), ("formula shift", shift(phi_f, lr_f)),
                ("direct minus formula shift", shift(phi_d, lr_d) - shift(phi_f, lr_f)),
                ("LR formula minus direct, publisher", hit(lr_f, pub) - hit(lr_d, pub)),
                ("LR formula minus direct, NIST", hit(lr_f, nist) - hit(lr_d, nist))):
    add("2024 IDs", name, x, block, m, draws)
print("Phi: same class under both rules on", (phi_d == phi_f).sum(), "of", len(data))

# Macro F1 over LOW to CRITICAL, recomputed in every draw
def cells(pred, ref):
    return np.stack([[np.bincount(block, w, minlength=m) for w in
                      ((pred == c) & (ref == c), pred == c, ref == c)] for c in CLASSES[1:]]).transpose(2, 0, 1)
f1 = lambda c: (2 * c[..., 0] / (c[..., 1] + c[..., 2])).mean(-1)
parts = {(s, r): cells(p, y) for s, p in (("phi", phi_d), ("lr", lr_d)) for r, y in (("p", pub), ("n", nist))}
change = lambda v: (v["phi", "n"] - v["lr", "n"]) - (v["phi", "p"] - v["lr", "p"])
point = change({k: f1(c.sum(0)) for k, c in parts.items()})
boot = change({k: f1(np.tensordot(draws, c, 1)) for k, c in parts.items()})
rows.append(["2024 IDs", "macro F1 shift, four classes, direct", len(data), m] +
            [round(100 * v, 4) for v in (point, *np.quantile(boot, [.025, .975]))])

# 2026 encoders, three seeds averaged
for period, (cases, ids, probs) in PERIODS.items():
    data, col = read(REV / "E2021_2025" / cases)
    pub, nist = col("publisher_tier"), col("nist_tier")
    block, m, draws = cluster(col("publisher"))
    for model, label in ENCODERS.items():
        x = np.zeros(len(data))
        for sign, code, lr in ((1, "n", "trained_nist"), (-1, "p", "trained_publisher")):
            for seed in (1, 2, 3):
                with gzip.open(REV / "_AB" / f"B_{model}_{code}_{seed}.json.gz", "rt") as f:
                    run = json.load(f)
                pred = dict(zip(run[ids], CLASSES[np.asarray(run[probs]).argmax(1)]))
                x += sign * shift(np.array([pred[r["cve"]] for r in data]), col(lr)) / 3
        add(period, f"{label}, NIST-trained minus publisher-trained shift", x, block, m, draws)

with open("results/paired_contrasts.csv", "w", newline="", encoding="utf8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("sample contrast n publishers estimate low high".split())
    w.writerows(rows)
for r in rows: print(*r, sep=" | ")
