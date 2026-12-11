import numpy as np
from pilot import RESULTS, write_table
import review_capacity as rc

def run(draws_n=10000):
    import csv, gzip, json
    from pilot import MODELS, UP
    from ranking import HIGH
    rows = sorted(csv.DictReader((RESULTS/"paired_cases.csv").open(encoding="utf8")), key=lambda r: r["cve"])
    keys = [r["cve"] for r in rows]; _, pub = np.unique([r["publisher"] for r in rows], return_inverse=True)
    groups = []
    for model in MODELS:
        with gzip.open(UP/"results"/f"preds_{model}.jsonl.gz", "rt", encoding="utf8") as f:
            s = {r["cve_id"]: r["pred_cvss_score"] + (10*rc.TIER[r["pred_severity"]] if model == "lr_direct" else 0) for r in map(json.loads, f)}
        groups.append(np.unique(-np.array([s[k] for k in keys]), return_inverse=True)[1])
    refs = [np.array([r[n+"_tier"] in HIGH for r in rows]) for n in ("publisher", "nist")]
    n = len(keys); fr = np.array(sorted([i/10 for i in range(1, 8)] + [6370/n, 7255/n]))
    calc = lambda w: np.array([[rc.missed_rate(g, w, h, np.maximum(1, np.rint(fr*w.sum())).astype(int)) for h in refs] for g in groups])
    obs = calc(np.ones(n)); m = pub.max()+1
    draws = np.random.default_rng(42).multinomial(m, np.full(m, 1/m), size=draws_n)
    boot = np.stack([np.diff(calc(d[pub]), axis=0)[0] for d in draws])
    lo, med, hi = np.quantile(boot, [.025, .5, .975], axis=0)
    np.save(RESULTS/"rev"/"capacity_boot.npy", boot)
    write_table(RESULTS/"rev"/"capacity_curve_10k.csv", ["reference", "k", "capacity_fraction", "lr_miss", "phi_miss", "difference",
                "cluster_low", "cluster_high", "boot_median", "boot_mean", "draws"],
                [(ref, int(np.rint(f*n)), f, *obs[:, j, i], obs[1, j, i]-obs[0, j, i], lo[j, i], hi[j, i], med[j, i], boot[:, j, i].mean(), draws_n)
                 for j, ref in enumerate(("publisher", "nist")) for i, f in enumerate(fr)])

if __name__ == "__main__":
    (RESULTS/"rev").mkdir(exist_ok=True); run()
