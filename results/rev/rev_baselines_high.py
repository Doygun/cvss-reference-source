import csv, json
from collections import Counter
from pathlib import Path
E = Path(__file__).parent / "E2021_2025"
def rows(p): return list(csv.DictReader(open(p, encoding="utf8")))
def macro_recall(y, p):
    cls = sorted(set(y)); return sum(sum(1 for a, b in zip(y, p) if a == c and b == c) / sum(1 for a in y if a == c) for c in cls) / len(cls)
out = {}
t = rows(E / "temporal_cases.csv")
for ref in ("publisher", "nist"):
    y = [r[ref + "_tier"] for r in t]
    out[f"test2026_{ref}_class_share"] = {k: v / len(y) for k, v in Counter(y).most_common()}
    for c in ("HIGH", "MEDIUM"):
        out[f"always_{c}_{ref}"] = {"accuracy": sum(a == c for a in y) / len(y), "macro_recall": macro_recall(y, [c] * len(y)), "n": len(y)}
rp = rows(E / "replication/replication_cases.csv")
out["replication_inter_agency"] = {"n": len(rp), "same_class": sum(r["publisher_tier"] == r["nist_tier"] for r in rp),
                                   "inter_agency_agreement": sum(r["publisher_tier"] == r["nist_tier"] for r in rp) / len(rp)}
json.dump(out, open(E / "rev/baselines_high.json", "w", encoding="utf8"), indent=2)
print(json.dumps(out, indent=2))
