import csv, numpy as np
from sklearn.metrics import f1_score
from pilot import write_table
from ranking import HIGH
rows = list(csv.DictReader(open("results/paired_cases.csv", encoding="utf8")))
out = []
for ref in ("publisher", "nist"):
    y = np.array([r[ref+"_tier"] for r in rows]); high = np.isin(y, list(HIGH))
    for m in ("lr", "phi", "always_MEDIUM"):
        p = np.full(len(y), "MEDIUM") if m == "always_MEDIUM" else np.array([r[m] for r in rows])
        f = np.isin(p, list(HIGH))
        out.append((ref, m, len(y), 100*np.mean(p == y), 100*f1_score(y, p, labels=sorted(set(y)), average="macro", zero_division=0),
                    100*np.mean(~f[high]), 100*np.mean(f[~high])))
from pathlib import Path
write_table(Path("results/rev/table2.csv"), ["reference", "model", "n", "agreement", "macro_f1", "miss_rate", "false_high_rate"], out)
for o in out: print(*[round(x, 2) if isinstance(x, float) else x for x in o])
