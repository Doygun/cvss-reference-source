import csv
import gzip
import json

import numpy as np

from pilot import MODELS, RESULTS, UP, write_table
from ranking import HIGH

TIER = {"CRITICAL":3,"HIGH":2,"MEDIUM":1,"LOW":0}

def missed_rate(group, weights, high, budgets):

    counts = np.bincount(group, weights=weights)
    relevant = np.bincount(group, weights=weights * high, minlength=len(counts))
    cumulative = counts.cumsum()
    reached = np.searchsorted(cumulative, budgets)
    taken_before = cumulative[reached] - counts[reached]
    fraction = (budgets - taken_before) / counts[reached]
    found = relevant.cumsum()[reached] - (1-fraction)*relevant[reached]
    return 1-found/relevant.sum()

def run():
    with (RESULTS/"paired_cases.csv").open(encoding="utf8") as f:
        rows = sorted(csv.DictReader(f),key=lambda r:r["cve"])
    keys = [r["cve"] for r in rows]
    _,pub = np.unique([r["publisher"] for r in rows],return_inverse=True)
    groups = []
    for model in MODELS:
        with gzip.open(UP/"results"/f"preds_{model}.jsonl.gz","rt",encoding="utf8") as f:

            scores = {r["cve_id"]:r["pred_cvss_score"] + (10*TIER[r["pred_severity"]] if model=="lr_direct" else 0)
                      for r in map(json.loads,f)}
        _,group = np.unique(-np.array([scores[key] for key in keys]),return_inverse=True)
        groups.append(group)
    refs = [np.array([r[name+"_tier"] in HIGH for r in rows]) for name in ("publisher","nist")]
    n = len(keys)
    fractions = np.array(sorted([i/10 for i in range(1,8)] + [6370/n,7255/n]))
    def calculate(weights):
        budgets = np.maximum(1,np.rint(fractions*weights.sum())).astype(int)
        return np.array([[missed_rate(g,weights,h,budgets) for h in refs] for g in groups])
    observed = calculate(np.ones(n))
    m = pub.max()+1
    draws = np.random.default_rng(42).multinomial(m,np.full(m,1/m),size=2000)
    boot = np.stack([np.diff(calculate(draw[pub]),axis=0)[0] for draw in draws])
    lo,hi = np.quantile(boot,[.025,.975],axis=0)
    data = [(ref,np.rint(frac*n).astype(int),frac,*observed[:,j,i],observed[1,j,i]-observed[0,j,i],
             lo[j,i],hi[j,i]) for j,ref in enumerate(("publisher","nist")) for i,frac in enumerate(fractions)]
    write_table(RESULTS/"review"/"capacity_curve.csv",["reference","k","capacity_fraction","lr_miss",
                "phi_miss","difference","cluster_low","cluster_high"],data)

if __name__ == "__main__":
    (RESULTS/"review").mkdir(exist_ok=True)
    run()
