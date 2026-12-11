import gzip
import os
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from fetch import COMMIT, FILES, RAW, UP, digest
from pilot import COMPONENTS, MODELS, PREDICTION_HASH, RESULTS, TIERS, classify, feed_items, write_table

SOURCES = ("publisher", "nist")
HIGH = {"HIGH", "CRITICAL"}
EXTRA = ("lr_bal_direct", "rf_direct", "lr_formula", "lr_bal_formula", "rf_formula", "phi35_lora_formula_test")

def paired_counts(a, b, labels):

    return np.array([[1, a == y, b == y, y in HIGH, y in HIGH and a not in HIGH,
                      y in HIGH and b not in HIGH] for y in labels], dtype=int)

def contrast(counts, w, metric):

    mix = counts[..., 0, :] * (1-w) + counts[..., 1, :] * w
    if metric == "accuracy":
        return (mix[..., 2] - mix[..., 1]) / mix[..., 0]
    denominator = mix[..., 3]
    return np.divide(mix[..., 5]-mix[..., 4], denominator,
                     out=np.full(denominator.shape, np.nan), where=denominator > 0)

def crossing(counts, metric):
    left, right = (2, 1) if metric == "accuracy" else (5, 4)
    if metric != "accuracy" and np.any(counts[:, 3] == 0):
        return None
    d0, d1 = counts[:, left] - counts[:, right]
    return float(-d0/(d1-d0)) if d0*d1 < 0 else None

def cluster_summary(cells, out, prefix):
    publishers = sorted(cells)
    blocks = np.stack([cells[p] for p in publishers])
    totals = blocks.sum(axis=0)
    rng = np.random.default_rng(42)
    draws = rng.multinomial(len(blocks), np.full(len(blocks), 1/len(blocks)), size=int(os.environ.get("F2_DRAWS", 2000)))
    boot = (draws @ blocks.reshape(len(blocks), -1)).reshape(-1, 2, 6)
    curve, switches, omissions = [], [], []
    for metric in ("accuracy", "high_miss_rate"):
        for w in np.linspace(0, 1, 21):
            sample = contrast(boot, w, metric)
            valid = sample[np.isfinite(sample)]
            low, high = np.quantile(valid, [.025, .975]) if len(valid) else (None, None)
            curve.append((metric, w, contrast(totals, w, metric), low, high, len(valid)))
        roots = [x for block in boot if (x := crossing(block, metric)) is not None]
        lo, hi = np.quantile(roots, [.025,.975]) if roots else (None,None)
        switches.append((metric, crossing(totals, metric), len(roots), len(boot), lo, hi))
        for pub, block in zip(publishers, blocks):
            rest = totals-block
            if rest[0,0]:
                omissions.append((metric,pub,block[0,0],contrast(rest,0,metric),contrast(rest,1,metric),
                                  crossing(rest,metric)))
    write_table(out/f"{prefix}_curve.csv", ["metric","nist_weight","B_minus_A","cluster_low",
                "cluster_high","valid_draws"], curve)
    write_table(out/f"{prefix}_switch.csv", ["metric","crossing","crossing_draws","all_draws",
                "conditional_low","conditional_high"], switches)
    write_table(out/f"{prefix}_omit_publisher.csv", ["metric","omitted","omitted_n",
                "publisher_gap","nist_gap","crossing"], omissions)

def load_system(name):
    path = UP/"results"/f"preds_{name}.jsonl.gz"
    values = {}
    with gzip.open(path, "rt", encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            key = row["cve_id"]
            if key in values:
                raise ValueError(f"Tekrarlanan tahmin: {key}")
            values[key] = row.get("pred_severity") if row["parsed"] else None
    return values, digest(path)

def run(out):
    path = RAW/"CVE-2024.json.xz"
    if digest(path) != FILES[path.name][1]:
        raise ValueError("2024 kesiti değişmiş")
    systems, hashes = {}, {}
    for model in (*MODELS, *EXTRA):
        systems[model], hashes[model] = load_system(model)
        if model in PREDICTION_HASH and hashes[model] != PREDICTION_HASH[model]:
            raise ValueError(model)
    common = systems[MODELS[0]].keys()
    if any(values.keys() != common for values in systems.values()):
        raise ValueError("Sistemler aynı test grubunu kapsamıyor")
    cells = defaultdict(lambda: np.zeros((2,6), dtype=int))
    by_year = defaultdict(lambda: np.zeros((2,6), dtype=int))
    groups = defaultdict(Counter)
    scores = defaultdict(Counter)
    evidence = []
    for cve in feed_items(path):
        key = cve["id"]
        if key not in common or cve["vulnStatus"] == "Rejected":
            continue
        _, refs = classify(cve)
        if not all(refs.values()):
            continue
        pub = cve["sourceIdentifier"].lower()
        p, n = [refs[s] for s in SOURCES]
        labels = p["baseSeverity"], n["baseSeverity"]
        a, b = [systems[m][key] for m in MODELS]
        if a not in TIERS or b not in TIERS:
            raise ValueError("Ana çiftte kullanılamayan tahmin")
        counts = paired_counts(a,b,labels)
        cells[pub] += counts
        by_year[cve["published"][:4]] += counts
        changes = [k for k,v in COMPONENTS.items() if p[v] != n[v]]
        group = changes[0] if len(changes)==1 else ("multiple" if changes else "identical")
        g = groups[group]
        g["n"] += 1
        g["tier_changed"] += labels[0] != labels[1]
        g["high_boundary_changed"] += (labels[0] in HIGH) != (labels[1] in HIGH)
        g["gap_p"] += int(counts[0,2]-counts[0,1])
        g["gap_n"] += int(counts[1,2]-counts[1,1])
        for model, predictions in systems.items():
            val = predictions[key]
            for source,y in zip(SOURCES,labels):
                s = scores[model, source]
                s.update(n=1, correct=int(val == y), high=int(y in HIGH),
                         missed=int(y in HIGH and val not in HIGH), invalid=int(val not in TIERS),
                         false_high=int(y not in HIGH and val in HIGH), flagged=int(val in HIGH))
        evidence.append((key,pub,cve["published"],cve["lastModified"],p["vectorString"],n["vectorString"],
                         *labels,a,b,"|".join(changes)))
    cluster_summary(cells,out,"paired")
    write_table(out/"paired_publication_year.csv", ["published_year","n","publisher_gap","nist_gap",
                "crossing"], [(y,c[0,0],contrast(c,0,"accuracy"),contrast(c,1,"accuracy"),crossing(c,"accuracy"))
                for y,c in sorted(by_year.items())])
    write_table(out/"paired_cases.csv", ["cve","publisher","published","last_modified","publisher_v31",
                "nist_v31","publisher_tier","nist_tier","lr","phi","differing_components"], evidence)
    write_table(out/"component_groups.csv", ["component_group","n","tier_changed","high_boundary_changed",
                "phi_minus_lr_correct_publisher","phi_minus_lr_correct_nist","gap_change_correct_count"],
                [(k,v["n"],v["tier_changed"],v["high_boundary_changed"],v["gap_p"],v["gap_n"],
                  v["gap_n"]-v["gap_p"]) for k,v in sorted(groups.items())])
    write_table(out/"system_comparison.csv", ["system","reference","n","correct","accuracy","n_high",
                "missed_high","high_miss_rate","invalid","flagged","false_high","false_high_rate"],
                [(m,s,v["n"],v["correct"],v["correct"]/v["n"],v["high"],v["missed"],v["missed"]/v["high"],
                  v["invalid"],v["flagged"],v["false_high"],v["false_high"]/(v["n"]-v["high"]))
                 for (m,s),v in scores.items()])
    (out/"ranking_inputs.json").write_text(json.dumps(dict(upstream=COMMIT, hashes=hashes,
                archive_sha256=FILES[path.name][1]),indent=2),encoding="utf8")

if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=RESULTS) as scratch:
        run(Path(scratch))
        for file in Path(scratch).iterdir():
            file.replace(RESULTS/file.name)
