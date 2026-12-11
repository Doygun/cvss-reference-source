import csv
import gzip
import json
from collections import Counter, defaultdict

import numpy as np

from pilot import RESULTS, UP, MODELS, write_table
from ranking import HIGH

def audit(filename, first, second):
    groups = defaultdict(lambda: np.zeros(3, dtype=int))
    errors = defaultdict(Counter)
    ids = set()
    with (RESULTS / filename).open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            key = row["cve"]
            if key in ids:
                raise ValueError(key)
            ids.add(key)
            counts = groups[row["publisher"]]
            counts[0] += 1
            for i, source in enumerate(("publisher", "nist"), 1):
                label = row[source + "_tier"]
                counts[i] += int(row[second] == label) - int(row[first] == label)
                for model in (first, second):
                    high = row[model] in HIGH
                    errors[source, model]["fp"] += high and label not in HIGH
                    errors[source, model]["fn"] += not high and label in HIGH
    blocks = np.stack([groups[publisher] for publisher in sorted(groups)])
    n, gap_p, gap_n = blocks.sum(axis=0)
    m = len(blocks)
    draw = np.random.default_rng(42).multinomial(m, np.full(m, 1/m), size=10000)
    boot = draw @ blocks
    delta = (boot[:,2] - boot[:,1]) / boot[:,0]
    low, high = np.quantile(delta, [.025,.975])
    per_publisher = (blocks[:,2]-blocks[:,1])/blocks[:,0]
    equally_weighted = np.mean(per_publisher)

    eq_low, eq_high = np.quantile(draw @ per_publisher / m, [.025,.975])
    row = (filename,first,second,n,m,gap_p/n,gap_n/n,(gap_n-gap_p)/n,low,high,equally_weighted,eq_low,eq_high)
    sensitivity = []
    order = np.argsort(-blocks[:,0],kind="stable")
    for drop in (0,1,2,3,5,10):
        indices = order[drop:]
        remaining = blocks[indices]
        obs = remaining.sum(axis=0)
        sample = draw[:,indices] @ remaining
        p,nist = sample[:,1]/sample[:,0],sample[:,2]/sample[:,0]
        sensitivity.append((filename,drop,len(indices),*obs,obs[1]/obs[0],obs[2]/obs[0],
                            *np.quantile(p,[.025,.975]),*np.quantile(nist,[.025,.975]),
                            *np.quantile(nist-p,[.025,.975])))
    costs = []
    for source in ("publisher","nist"):
        a,b = errors[source,first],errors[source,second]
        saved_fn, extra_fp = a["fn"]-b["fn"], b["fp"]-a["fp"]
        costs.append((filename,source,first,second,a["fn"],b["fn"],a["fp"],b["fp"],saved_fn,extra_fp,
                      extra_fp/saved_fn if saved_fn>0 and extra_fp>=0 else None))
    return row,costs,sensitivity

def fixed_workload():
    with (RESULTS/"paired_cases.csv").open(encoding="utf8",newline="") as f:
        cases = {r["cve"]:r for r in csv.DictReader(f)}
    rows = []
    for model in MODELS:
        with gzip.open(UP/"results"/f"preds_{model}.jsonl.gz","rt",encoding="utf8") as f:
            scores = {r["cve_id"]:r["pred_cvss_score"] for r in map(json.loads,f) if r["cve_id"] in cases}
        if scores.keys() != cases.keys() or any(not (0 <= v <= 10) for v in scores.values()):
            raise ValueError("Eksik veya geçersiz model puanı")
        keys = sorted(scores)
        values = np.array([scores[k] for k in keys])
        for k in (6370,7255):
            threshold = np.sort(values)[-k]
            above, tied = values>threshold, values==threshold
            share = (k-above.sum())/tied.sum()
            weights = above.astype(float)+tied*share
            assert np.isclose(weights.sum(),k)
            for ref in ("publisher","nist"):
                high = np.array([cases[key][ref+"_tier"] in HIGH for key in keys])
                missed = np.sum((1-weights)*high)
                rows.append((model,ref,k,threshold,above.sum(),tied.sum(),share,high.sum(),missed,missed/high.sum()))
    return rows

if __name__ == "__main__":
    out = RESULTS / "review"
    out.mkdir(exist_ok=True)
    contrasts, costs, sensitivity = [], [], []
    for args in (("paired_cases.csv","lr","phi"),("temporal_cases.csv","trained_publisher","trained_nist")):
        row,loss,checks = audit(*args)
        contrasts.append(row)
        costs.extend(loss)
        sensitivity.extend(checks)
    write_table(out/"paired_interaction.csv",["cohort","A","B","n","publishers","gap_p","gap_n",
                "interaction","cluster_low","cluster_high","publisher_macro_interaction",
                "publisher_macro_low","publisher_macro_high"],contrasts)
    write_table(out/"decision_cost.csv",["cohort","reference","A","B","fn_a","fn_b","fp_a","fp_b",
                "avoided_fn","extra_fp","break_even_fn_to_fp"],costs)
    write_table(out/"publisher_sensitivity.csv",["cohort","top_removed","groups","n","p_count","n_count",
                "p_gap","n_gap","p_low","p_high","n_low","n_high","interaction_low","interaction_high"],
                sensitivity)
    write_table(out/"fixed_workload.csv",["system","reference","k","cut_score","above","tied","tie_fraction",
                "high_n","expected_missed","expected_miss_rate"],fixed_workload())
