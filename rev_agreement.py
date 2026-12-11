import csv, json
import numpy as np
from sklearn.metrics import f1_score
from pilot import RESULTS, write_table

def load(f): return list(csv.DictReader((RESULTS/f).open(encoding="utf8")))
def macro_f1(pred, ref):

    return f1_score(ref, pred, labels=sorted(set(ref)), average="macro", zero_division=0)

rows, info = [], {}
for f, models in (("paired_cases.csv", ("lr", "phi")), ("temporal_cases.csv", ("trained_publisher", "trained_nist"))):
    r = load(f); p = [x["publisher_tier"] for x in r]; n = [x["nist_tier"] for x in r]
    agree = sum(a == b for a, b in zip(p, n))
    info[f] = dict(n=len(r), same_class=agree, inter_agency_agreement=agree/len(r))
    for m in models + ("always_MEDIUM",):
        pred = [x[m] for x in r] if m in models else ["MEDIUM"]*len(r)
        for ref, lab in (("publisher", p), ("nist", n)):
            rows.append((f, m, ref, len(r), np.mean(np.array(pred) == np.array(lab)), macro_f1(pred, lab), len(set(lab))))
write_table(RESULTS/"rev"/"macro_f1_current.csv", ["cohort", "model", "reference", "n", "accuracy", "macro_f1", "classes"], rows)
(RESULTS/"rev"/"inter_agency.json").write_text(json.dumps(info, indent=2), encoding="utf8")
print(json.dumps(info, indent=1)); [print(*x[:3], f"{100*x[4]:.2f} {100*x[5]:.2f}") for x in rows]
